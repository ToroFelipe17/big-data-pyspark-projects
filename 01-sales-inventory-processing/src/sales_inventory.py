from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    count,
    desc,
    sum as spark_sum,
    to_date,
    when,
)


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"


def crear_sesion_spark() -> SparkSession:
    """Crea una sesión local de Spark para el prototipo de eComTech."""
    return (
        SparkSession.builder
        .appName("eComTechBigData")
        .master("local[*]")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )


def cargar_datos(spark: SparkSession):
    """Carga los archivos CSV utilizados en la demostración."""
    ventas = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv(str(DATA_DIR / "ventas_ecomtech.csv"))
    )

    inventario = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv(str(DATA_DIR / "inventario_ecomtech.csv"))
    )

    carritos = (
        spark.read
        .option("header", True)
        .option("inferSchema", True)
        .csv(str(DATA_DIR / "carritos_ecomtech.csv"))
    )

    return ventas, inventario, carritos


def procesar_ventas(ventas):
    """Limpia las ventas y calcula unidades e ingresos por producto."""
    ventas_validas = (
        ventas
        .dropDuplicates(["venta_id"])
        .filter(col("estado_pago") == "APROBADO")
        .dropna(
            subset=[
                "venta_id",
                "producto_id",
                "precio_unitario",
                "cantidad",
            ]
        )
        .withColumn("fecha", to_date("fecha"))
        .withColumn(
            "total_venta",
            col("precio_unitario") * col("cantidad"),
        )
    )

    resumen_ventas = (
        ventas_validas
        .groupBy("producto_id", "producto")
        .agg(
            spark_sum("cantidad").alias("unidades_vendidas"),
            spark_sum("total_venta").alias("ingresos_generados"),
        )
        .orderBy(desc("unidades_vendidas"))
    )

    return ventas_validas, resumen_ventas


def analizar_inventario(resumen_ventas, inventario):
    """Relaciona la demanda con el stock actual de cada producto."""
    datos_inventario = inventario.select(
        "producto_id",
        "stock_actual",
        "stock_minimo",
    )

    return (
        resumen_ventas
        .join(datos_inventario, "producto_id", "left")
        .withColumn(
            "estado_stock",
            when(
                col("stock_actual") <= col("stock_minimo"),
                "CRITICO",
            ).otherwise("DISPONIBLE"),
        )
        .select(
            "producto",
            "unidades_vendidas",
            "ingresos_generados",
            "stock_actual",
            "stock_minimo",
            "estado_stock",
        )
        .orderBy(desc("unidades_vendidas"))
    )


def analizar_carritos(carritos):
    """Identifica carritos abandonados después de diez minutos."""
    carritos_abandonados = (
        carritos
        .filter(
            (col("estado") == "ABANDONADO")
            & (col("minutos_inactividad") >= 10)
        )
        .select(
            "sesion_id",
            "producto_id",
            "producto",
            "categoria",
            "precio",
            "minutos_inactividad",
        )
        .orderBy(desc("minutos_inactividad"))
    )

    resumen_abandonos = (
        carritos_abandonados
        .groupBy("producto_id", "producto")
        .agg(
            count("*").alias("cantidad_abandonos")
        )
        .orderBy(desc("cantidad_abandonos"))
    )

    return carritos_abandonados, resumen_abandonos


def main() -> None:
    spark = crear_sesion_spark()
    spark.sparkContext.setLogLevel("ERROR")

    try:
        ventas, inventario, carritos = cargar_datos(spark)

        ventas_validas, resumen_ventas = procesar_ventas(ventas)
        estado_inventario = analizar_inventario(
            resumen_ventas,
            inventario,
        )

        carritos_abandonados, resumen_abandonos = (
            analizar_carritos(carritos)
        )

        print("\n=== VALIDACION DE LOS DATOS ===")
        print(f"Registros originales de ventas: {ventas.count()}")
        print(f"Ventas aprobadas y sin duplicados: {ventas_validas.count()}")

        print("\n=== RESUMEN DE VENTAS POR PRODUCTO ===")
        resumen_ventas.show(truncate=False)

        print("\n=== ESTADO DEL INVENTARIO ===")
        estado_inventario.show(truncate=False)

        print("\n=== CARRITOS ABANDONADOS ===")
        carritos_abandonados.show(truncate=False)

        print("\n=== ABANDONOS ACUMULADOS POR PRODUCTO ===")
        resumen_abandonos.show(truncate=False)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
