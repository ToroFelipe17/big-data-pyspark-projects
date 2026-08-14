import os
import sys
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql.functions import (
    col,
    count,
    countDistinct,
    date_format,
    desc,
    lit,
    lower,
    regexp_replace,
    row_number,
    sum as spark_sum,
    to_date,
    translate,
    trim,
    when,
)


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
OUTPUT_DIR = BASE_DIR.parent / "results" / "resumen_mensual"
WINDOWS_LOCALFS_JAR = BASE_DIR / "windows-localfs.jar"
PERIODO = "2026-07"

# Reglas simples, visibles y reproducibles para la clasificación académica.
PATRON_NEGATIVO = (
    r"(danad|roto|golpe|rayad|quebrad|no funciona|no funcionan|falla|"
    r"se apaga|no enciende|dura poco|descarga rapido|no carga|pixel|"
    r"parpadea|mancha|demor|retraso|llego tarde)"
)
PATRON_INTENCION = r"(quiero comprar|me interesa comprar|voy a comprar|lo comprare)"
PATRONES_PROBLEMA = {
    "daño físico": r"(danad|roto|golpe|rayad|quebrad|abollad)",
    "batería": r"(bateria|dura poco|descarga rapido|no carga)",
    "pantalla": r"(pantalla|pixel|parpadea|mancha)",
    "entrega": r"(entrega|envio|demor|retraso|llego tarde)",
    "funcionamiento": r"(no funciona|no funcionan|falla|se apaga|no enciende|defectuos)",
}


def crear_sesion_spark() -> SparkSession:
    """Crea una sesión local pequeña y apropiada para la demostración."""
    return (
        SparkSession.builder.appName("eComTech-S8-ETL")
        .master("local[*]")
        .config("spark.jars", str(WINDOWS_LOCALFS_JAR))
        .config("spark.driver.extraClassPath", str(WINDOWS_LOCALFS_JAR))
        .config("spark.executor.extraClassPath", str(WINDOWS_LOCALFS_JAR))
        .config("spark.hadoop.fs.file.impl", "ecomtech.WindowsRawLocalFileSystem")
        .config("spark.hadoop.fs.file.impl.disable.cache", "true")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )


def cargar_ventas(spark: SparkSession) -> DataFrame:
    """Lee el CSV y aplica selección de columnas y filtros tempranos."""
    return (
        spark.read.option("header", True)
        .option("inferSchema", True)
        .csv(str(DATA_DIR / "ventas.csv"))
        .select(
            "venta_id",
            "fecha",
            "producto_id",
            "producto",
            "precio_unitario",
            "cantidad",
            "estado_pago",
        )
        .dropDuplicates(["venta_id"])
        .withColumn("fecha", to_date("fecha"))
        .filter(
            (col("estado_pago") == "APROBADO")
            & (date_format("fecha", "yyyy-MM") == PERIODO)
        )
        .withColumn("ingreso_venta", col("precio_unitario") * col("cantidad"))
    )


def procesar_interacciones(spark: SparkSession) -> DataFrame:
    """Limpia el JSON y transforma texto libre en variables analizables."""
    origen = (
        spark.read.json(str(DATA_DIR / "interacciones.json"))
        .select(
            "producto_id",
            "fecha_hora",
            "plataforma",
            "dispositivo",
            "navegador",
            "texto",
        )
        .withColumn("fecha", to_date("fecha_hora"))
        .filter(date_format("fecha", "yyyy-MM") == PERIODO)
    )

    texto_limpio = trim(
        regexp_replace(
            regexp_replace(
                regexp_replace(
                    translate(lower(col("texto")), "áéíóúüñ", "aeiouun"),
                    r"https?://\S+|www\.\S+",
                    " ",
                ),
                r"[^a-z0-9 ]",
                " ",
            ),
            r"\s+",
            " ",
        )
    )

    transformadas = origen.withColumn("texto_limpio", texto_limpio).withColumn(
        "opinion_negativa", col("texto_limpio").rlike(PATRON_NEGATIVO)
    )

    categoria = when(~col("opinion_negativa"), lit("sin problema"))
    for nombre, patron in PATRONES_PROBLEMA.items():
        categoria = categoria.when(col("texto_limpio").rlike(patron), lit(nombre))

    return (
        transformadas.withColumn("categoria_problema", categoria.otherwise("otro"))
        .withColumn("intencion_compra", col("texto_limpio").rlike(PATRON_INTENCION))
        .select(
            "producto_id",
            "fecha",
            lower(col("plataforma")).alias("plataforma"),
            lower(col("dispositivo")).alias("dispositivo"),
            lower(col("navegador")).alias("navegador"),
            "texto_limpio",
            "opinion_negativa",
            "categoria_problema",
            "intencion_compra",
        )
    )


def construir_resumen_mensual(
    ventas: DataFrame, interacciones: DataFrame
) -> DataFrame:
    """Agrega cada fuente y las une por producto_id sin duplicar ventas."""
    resumen_ventas = ventas.groupBy("producto_id", "producto").agg(
        countDistinct("venta_id").alias("cantidad_ventas"),
        spark_sum("cantidad").alias("unidades_vendidas"),
        spark_sum("ingreso_venta").alias("ingresos"),
    )

    resumen_opiniones = interacciones.groupBy("producto_id").agg(
        spark_sum(when(col("opinion_negativa"), 1).otherwise(0)).alias(
            "opiniones_negativas"
        )
    )

    frecuencia = (
        interacciones.filter(col("opinion_negativa"))
        .groupBy("producto_id", "categoria_problema")
        .agg(count("*").alias("frecuencia"))
    )
    ventana = Window.partitionBy("producto_id").orderBy(
        desc("frecuencia"), col("categoria_problema")
    )
    problema_principal = (
        frecuencia.withColumn("posicion", row_number().over(ventana))
        .filter(col("posicion") == 1)
        .select(
            "producto_id", col("categoria_problema").alias("problema_mas_frecuente")
        )
    )

    return (
        resumen_ventas.join(resumen_opiniones, "producto_id", "left")
        .join(problema_principal, "producto_id", "left")
        .fillna({"opiniones_negativas": 0, "problema_mas_frecuente": "sin problema"})
        .withColumn("periodo", lit(PERIODO))
        .select(
            "producto_id",
            "producto",
            "cantidad_ventas",
            "unidades_vendidas",
            "ingresos",
            "opiniones_negativas",
            "problema_mas_frecuente",
            "periodo",
        )
    )


def ejecutar_consulta_optimizada(spark: SparkSession) -> DataFrame:
    """Lee solo la partición y columnas necesarias mediante DataFrames."""
    return (
        spark.read.parquet(str(OUTPUT_DIR))
        .filter(col("periodo") == PERIODO)
        .select(
            "producto_id",
            "producto",
            "cantidad_ventas",
            "unidades_vendidas",
            "ingresos",
            "opiniones_negativas",
            "problema_mas_frecuente",
        )
        .filter(col("opiniones_negativas") > 0)
        .orderBy(desc("opiniones_negativas"), desc("ingresos"))
    )


def mostrar_estructura_resultados() -> None:
    """Imprime una vista compacta de la partición creada para la captura."""
    print("\n=== ESTRUCTURA PARTICIONADA ===")
    print("results/")
    for ruta in sorted((BASE_DIR.parent / "results").rglob("*")):
        if ruta.name.startswith("."):
            continue
        nivel = len(ruta.relative_to(BASE_DIR.parent / "results").parts) - 1
        sufijo = "/" if ruta.is_dir() else ""
        print(f"{'  ' * (nivel + 1)}{ruta.name}{sufijo}")


def mostrar_resultado(resultado: DataFrame) -> None:
    """Presenta las filas del DataFrame con una tabla legible en PowerShell."""
    encabezado = (
        f"{'ID':<5} {'PRODUCTO':<20} {'VENTAS':>6} {'UNIDADES':>8} "
        f"{'INGRESOS':>9} {'NEGATIVAS':>9}  PROBLEMA PRINCIPAL"
    )
    print(encabezado)
    print("-" * len(encabezado))
    for fila in resultado.collect():
        print(
            f"{fila.producto_id:<5} {fila.producto:<20} "
            f"{fila.cantidad_ventas:>6} {fila.unidades_vendidas:>8} "
            f"{fila.ingresos:>9} {fila.opiniones_negativas:>9}  "
            f"{fila.problema_mas_frecuente}"
        )


def main() -> None:
    spark = crear_sesion_spark()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        ventas = cargar_ventas(spark)
        interacciones = procesar_interacciones(spark)
        resumen = construir_resumen_mensual(ventas, interacciones)

        resumen.coalesce(1).write.mode("overwrite").partitionBy("periodo").parquet(
            str(OUTPUT_DIR)
        )

        consulta_final = ejecutar_consulta_optimizada(spark)

        print("\n=== VALIDACION DEL ETL ===")
        print(f"Periodo analizado: {PERIODO}")
        print(f"Ventas validas del mes: {ventas.count()}")
        print(f"Interacciones del mes: {interacciones.count()}")
        print(
            "Opiniones negativas detectadas: "
            f"{interacciones.filter(col('opinion_negativa')).count()}"
        )
        print("\n=== RESULTADO FINAL OPTIMIZADO ===")
        mostrar_resultado(consulta_final)
        mostrar_estructura_resultados()
        print(f"\nParquet guardado en: {OUTPUT_DIR}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
