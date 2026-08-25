use('ecomtech_bi');

db.clientes.createIndex({ cliente_id: 1 }, { unique: true, name: 'ux_clientes_cliente_id' });
db.clientes.createIndex({ estado: 1, ciudad: 1 }, { name: 'ix_clientes_estado_ciudad' });

db.productos.createIndex({ producto_id: 1 }, { unique: true, name: 'ux_productos_producto_id' });
db.productos.createIndex({ categoria: 1, producto_id: 1 }, { name: 'ix_productos_categoria_producto' });

// The query uses category equality plus an ordered product key.
db.productos.find({ categoria: 'bed_bath_table' }).sort({ producto_id: 1 }).explain('executionStats');
