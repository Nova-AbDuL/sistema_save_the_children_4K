-- Datos de prueba (ficticios) para voluntariado_db
-- Ejecutar despues de voluntariado_db.sql
-- Todos los nombres, cedulas, telefonos y correos son inventados

USE voluntariado_db;

-- Ids de los catalogos (los crea voluntariado_db.sql)
-- rol 1=Administrador 2=Coordinador 3=Voluntario
-- metodo_pago 1=Efectivo 2=Transferencia 3=QR 4=Tarjeta
-- categoria_actividad 1=Alimentacion 2=Educacion 3=Salud 4=Medio ambiente 5=Abrigo 6=Recaudacion

-- Usuarios (2 administradores, 8 voluntarios y 2 coordinadores)
-- La contrasena de todos es Clave123
-- Aqui queda un texto provisional porque la app usa bcrypt y MySQL no lo calcula
-- Despues de ejecutar este script correr una sola vez:
-- python crear_claves_prueba.py

INSERT INTO usuario
  (id_rol, usuario, contrasena, cedula, extension_cedula, nombres, apellido_paterno, apellido_materno,
   telefono, correo, activo, id_admin_crea)
VALUES
  (1,'admin_laura','PENDIENTE','6000001','LP','Laura','Gutierrez','Rios','71000001','laura.admin@ejemplo.com',1,NULL),
  (1,'admin_carlos','PENDIENTE','6000002','LP','Carlos','Salinas','Paz','71000002','carlos.admin@ejemplo.com',1,NULL),
  (3,'maria_quispe','PENDIENTE','7000001','LP','Maria Elena','Quispe','Condori','70000001','maria.quispe@ejemplo.com',1,NULL),
  (3,'juan_mamani','PENDIENTE','7000002','LP','Juan Carlos','Mamani','Apaza','70000002','juan.mamani@ejemplo.com',1,NULL),
  (3,'ana_flores','PENDIENTE','7000003','CB','Ana Gabriela','Flores','Salazar','70000003','ana.flores@ejemplo.com',1,NULL),
  (3,'diego_condori','PENDIENTE','7000004','LP','Diego Alejandro','Condori','Ticona','70000004','diego.condori@ejemplo.com',1,NULL),
  (3,'lucia_vargas','PENDIENTE','7000005','SC','Lucia Fernanda','Vargas','Mendoza','70000005','lucia.vargas@ejemplo.com',1,NULL),
  (3,'pedro_choque','PENDIENTE','7000006','LP','Pedro Pablo','Choque','Yujra','70000006','pedro.choque@ejemplo.com',1,NULL),
  (3,'sofia_rojas','PENDIENTE','7000007','OR','Sofia Valentina','Rojas','Guzman','70000007','sofia.rojas@ejemplo.com',1,NULL),
  (3,'andres_limachi','PENDIENTE','7000008','LP','Andres Felipe','Limachi','Nina','70000008','andres.limachi@ejemplo.com',0,NULL),
  (2,'coord_rosa','PENDIENTE','6100001','LP','Rosa Elena','Mendoza','Quiroga','71100001','rosa.mendoza@ejemplo.com',1,'1'),
  (2,'coord_marcos','PENDIENTE','6100002','LP','Marcos','Huanca',NULL,'71100002','marcos.huanca@ejemplo.com',1,'1');
-- Los administradores (1 y 2) y los coordinadores (11 y 12) tambien tienen datos personales
-- Los coordinadores los creo el administrador 1

-- Voluntarios (usuarios 3 al 10)
-- Los datos personales estan en usuario, aqui solo lo propio del voluntario
-- Las fechas de registro y aprobacion tienen valores fijos para que haya historia

INSERT INTO voluntario
  (id_usuario, estado, id_admin_aprueba, fecha_nacimiento, genero, direccion,
   ocupacion, contacto_emergencia, telefono_emergencia, fecha_registro, fecha_aprobacion)
VALUES
  (3, 'aprobado', 1, '2003-05-14', 'F', 'Calle Murillo 123, Zona Central', 'Estudiante', 'Rosa Condori', '70010001', '2026-09-01 10:15:00', '2026-09-02 09:00:00'),
  (4, 'aprobado', 1, '2001-11-30', 'M', 'Av. Buenos Aires 456, Gran Poder', 'Estudiante', 'Julio Mamani', '70010002', '2026-09-03 11:30:00', '2026-09-04 09:10:00'),
  (5, 'aprobado', 2, '1999-02-08', 'F', 'Calle Sucre 78, Sopocachi', 'Enfermera', 'Mario Flores', '70010003', '2026-09-05 16:00:00', '2026-09-06 10:20:00'),
  (6, 'aprobado', 2, '2002-07-21', 'M', 'Av. Arce 910, San Jorge', 'Estudiante', 'Elena Ticona', '70010004', '2026-09-10 08:45:00', '2026-09-11 09:30:00'),
  (7, 'aprobado', 1, '2000-12-03', 'F', 'Calle Loayza 22, Centro', 'Disenadora', 'Pablo Vargas', '70010005', '2026-09-15 14:20:00', '2026-09-16 09:00:00'),
  (8, 'aprobado', 1, '1998-04-17', 'M', 'Calle Comercio 305, Miraflores', 'Contador', 'Teresa Yujra', '70010006', '2026-09-20 12:10:00', '2026-09-21 09:45:00'),
  (9, 'pendiente', NULL, '2004-01-25', 'F', 'Av. Camacho 67, Centro', 'Estudiante', 'Daniel Rojas', '70010007', '2026-11-15 17:05:00', NULL),
  (10, 'rechazado', 2, '2005-09-09', 'M', 'Calle Potosi 140, Obrajes', 'Estudiante', 'Carmen Nina', '70010008', '2026-10-01 09:30:00', '2026-10-03 10:00:00');

-- Lugares

INSERT INTO lugar (nombre, direccion, macrodistrito, referencia) VALUES
  ('Oficina central', 'Av. 6 de Agosto 1000', 'Centro', 'Frente a la plaza'),
  ('Plaza Villarroel', 'Zona Sopocachi', 'Centro', NULL),
  ('Colegio San Andres', 'Calle 5 de Obrajes', 'Sur', NULL),
  ('Biblioteca municipal', 'Calle Mercado 200', 'Centro', 'Segundo piso'),
  ('Parque Urbano Central', 'Av. del Poeta', 'Centro', 'Entrada principal'),
  ('Av. Costanera', 'Zona Sur', 'Sur', NULL);

-- Actividades
-- imagen es el nombre del archivo de la foto

INSERT INTO actividad
  (id_categoria, id_lugar, estado, nombre, descripcion, fecha, hora_inicio, hora_fin, cupo, imagen)
VALUES
  (5, 2, 'finalizada', 'Campana de abrigo', 'Reparto de ropa de abrigo a familias del barrio', '2026-10-10', '09:00', '13:00', 15, 'campana_abrigo.jpg'),
  (3, 3, 'finalizada', 'Feria de salud infantil', 'Controles medicos basicos para ninos', '2026-10-24', '08:30', '14:00', 20, 'feria_salud.jpg'),
  (1, 1, 'programada', 'Entrega de canastas', 'Armado y entrega de canastas de alimentos', '2026-11-28', '09:00', '12:00', 12, 'entrega_canastas.jpg'),
  (2, 4, 'programada', 'Taller de lectura', 'Lectura y juegos para ninos de primaria', '2026-12-05', '15:00', '17:30', 10, 'taller_lectura.jpg'),
  (4, 5, 'en_curso', 'Limpieza del parque', 'Jornada de limpieza y reciclaje', '2026-11-19', '15:00', '18:00', 25, 'limpieza_parque.jpg'),
  (6, 6, 'cancelada', 'Maraton solidaria', 'Carrera para recaudar fondos', '2026-11-08', '07:00', '11:00', 100, 'maraton_solidaria.jpg');

-- Coordinadores de las actividades (id_coordinador es el id del usuario coordinador)
-- actividad 3 = Entrega de canastas, 4 = Taller de lectura, 5 = Limpieza del parque (en curso)

INSERT INTO actividad_coordinador (id_actividad, id_coordinador, id_admin_asigna) VALUES
  (3, 11, 1),
  (4, 12, 1),
  (5, 11, 1),
  (5, 12, 1);

-- Postulaciones
-- origen es voluntario si se postulo o administrador si fue designado
-- La actividad 6 esta cancelada y no tiene postulaciones
-- Las postulaciones se numeran de 1 a 12 en el orden de este INSERT

INSERT INTO postulacion
  (id_voluntario, id_actividad, estado, id_admin_resuelve, fecha_postulacion, fecha_resolucion, motivo, observacion, origen)
VALUES
  (1, 1, 'aceptada', 1, '2026-10-01 09:30:00', '2026-10-02 10:00:00', 'Quiero ayudar a mi comunidad', NULL, 'voluntario'),
  (2, 1, 'aceptada', 1, '2026-10-01 11:00:00', '2026-10-02 10:05:00', 'Me gusta el trabajo social', NULL, 'voluntario'),
  (3, 1, 'aceptada', 2, '2026-10-02 15:40:00', '2026-10-03 09:20:00', 'Tengo tiempo libre los fines de semana', NULL, 'voluntario'),
  (1, 2, 'aceptada', 2, '2026-10-15 08:10:00', '2026-10-16 09:00:00', 'Estudio salud y quiero practicar', NULL, 'voluntario'),
  (4, 2, 'aceptada', 2, '2026-10-16 10:00:00', '2026-10-16 10:00:00', NULL, 'Designado por el administrador', 'administrador'),
  (5, 2, 'rechazada', 1, '2026-10-17 13:25:00', '2026-10-18 09:15:00', 'Quiero participar', 'Cupo de area medica completo', 'voluntario'),
  (2, 3, 'aceptada', 1, '2026-11-10 18:00:00', '2026-11-11 09:30:00', 'Ya participe antes y quiero repetir', NULL, 'voluntario'),
  (3, 3, 'pendiente', NULL, '2026-11-14 12:45:00', NULL, 'Quiero ayudar con las canastas', NULL, 'voluntario'),
  (6, 3, 'pendiente', NULL, '2026-11-15 19:10:00', NULL, 'Me gustaria colaborar', NULL, 'voluntario'),
  (1, 4, 'pendiente', NULL, '2026-11-16 20:00:00', NULL, 'Me encanta leer con ninos', NULL, 'voluntario'),
  (4, 5, 'aceptada', 1, '2026-11-12 09:00:00', '2026-11-13 09:00:00', 'Cuidar el medio ambiente', NULL, 'voluntario'),
  (5, 5, 'aceptada', 1, '2026-11-13 09:00:00', '2026-11-13 09:00:00', NULL, 'Designado por el administrador', 'administrador');

-- Asistencia
-- Solo para postulaciones aceptadas
-- Las horas salen de (hora_salida - hora_entrada) en la vista vista_horas_voluntario
-- La actividad 5 sigue en curso, la postulacion 11 ya entro pero no tiene hora de salida
-- Las postulaciones 3 (falta sin justificar) y 12 (falta justificada) sirven para probar las faltas

INSERT INTO asistencia (id_postulacion, estado, hora_entrada, hora_salida, observacion) VALUES
  (1, 'presente', '09:00', '13:00', NULL),
  (2, 'presente', '09:00', '12:30', 'Se retiro un poco antes'),
  (3, 'ausente', NULL, NULL, 'No llego'),
  (4, 'presente', '08:30', '14:00', NULL),
  (5, 'presente', '08:30', '14:00', NULL),
  (11, 'presente', '15:00', NULL, NULL),
  (12, 'justificada', NULL, NULL, 'Aviso que tenia examen');

-- Faltas (historial)
-- La asistencia 3 es una falta vigente del voluntario 3 y la 12 una falta justificada
-- (asistencia 3 = id_asistencia 3, asistencia 12 = id_asistencia 7 por el orden del INSERT anterior)

INSERT INTO falta_voluntario (id_asistencia, id_voluntario, estado)
SELECT s.id_asistencia, p.id_voluntario, IF(s.estado = 'ausente', 'vigente', 'justificada')
FROM asistencia s JOIN postulacion p ON p.id_postulacion = s.id_postulacion
WHERE s.estado IN ('ausente', 'justificada');

-- Evaluaciones de admision
-- Los voluntarios 1 a 6 fueron aprobados y el 8 (usuario 10) rechazado, el 7 sigue pendiente
-- El 8 fue rechazado aunque el resultado automatico era aprobar, por eso tiene motivo_cambio

INSERT INTO evaluacion_admision
  (id_voluntario, tiene_disponibilidad, antecedentes_verificados, nivel_educativo, situacion_laboral,
   resultado_automatico, decision_final, motivo_cambio, id_admin)
VALUES
  (1, 1, 1, 'universitario', 'estudiante', 'aprobar', 'aprobar', NULL, 1),
  (2, 1, 1, 'universitario', 'estudiante', 'aprobar', 'aprobar', NULL, 1),
  (3, 1, 1, 'profesional', 'trabaja', 'aprobar', 'aprobar', NULL, 2),
  (4, 1, 1, 'universitario', 'estudiante', 'aprobar', 'aprobar', NULL, 2),
  (5, 1, 1, 'profesional', 'trabaja', 'aprobar', 'aprobar', NULL, 1),
  (6, 1, 1, 'profesional', 'trabaja', 'aprobar', 'aprobar', NULL, 1),
  (8, 1, 1, 'secundaria', 'estudiante', 'aprobar', 'rechazar', 'Direccion y contacto de emergencia no se pudieron confirmar', 2);

-- Donantes (4 personas y 2 empresas)

INSERT INTO donante
  (tipo_donante, razon_social, nombres, apellido_paterno, apellido_materno,
   ci_nit, correo, telefono, direccion, fecha_registro)
VALUES
  ('persona', NULL, 'Roberto Carlos', 'Zapata', 'Lopez', '6100001', 'roberto.zapata@ejemplo.com', '71100001',
   'Calle Ayacucho 50, Centro', '2026-09-12 10:00:00'),
  ('persona', NULL, 'Carmen Rosa', 'Aliaga', 'Pinto', '6100002', 'carmen.aliaga@ejemplo.com', '71100002',
   'Av. Montes 300, Pura Pura', '2026-09-25 15:30:00'),
  ('empresa', 'Distribuidora Andina Demo S.R.L.', NULL, NULL, NULL, '1020300011', 'contacto@andinademo.com', '22200003',
   'Av. Mariscal Santa Cruz 800', '2026-10-05 09:45:00'),
  ('persona', NULL, 'Miguel Angel', 'Torrez', 'Cruz', '6100004', 'miguel.torrez@ejemplo.com', '71100004',
   'Calle Colon 120, Miraflores', '2026-10-08 11:20:00'),
  ('empresa', 'Panaderia El Trigal Demo', NULL, NULL, NULL, '1020300022', 'ventas@trigaldemo.com', '22200005',
   'Calle Yanacocha 15', '2026-10-20 08:30:00'),
  ('persona', NULL, 'Patricia', 'Huanca', 'Reyes', '6100006', 'patricia.huanca@ejemplo.com', '71100006',
   'Av. Ballivian 700, Calacoto', '2026-11-02 17:00:00');

-- Donaciones (dinero y fisicas)
-- Dinero: id_metodo_pago, monto y moneda llenos, lo demas en NULL
-- Fisica: id_metodo_pago NULL, descripcion_especie y modalidad_entrega llenos
-- Recojo a domicilio: tambien direccion_recojo, macrodistrito_recojo, referencia_recojo,
-- coordenadas opcionales, fecha_recojo y estado_recojo

INSERT INTO donacion
  (id_donante, id_actividad, id_metodo_pago, tipo, monto, moneda, descripcion_especie,
   modalidad_entrega, direccion_recojo, macrodistrito_recojo, referencia_recojo, latitud_recojo, longitud_recojo,
   fecha_recojo, estado_recojo, nro_comprobante, fecha, observacion, estado, id_admin_confirma, fecha_confirmacion)
VALUES
  (1, 1, 1, 'dinero', 200.0, 'BOB', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2026-10-05', NULL, 'confirmada', 1, '2026-10-05 12:00:00'),
  (2, NULL, 3, 'dinero', 50.0, 'BOB', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'QR-0002', '2026-10-12', 'Pago por QR', 'confirmada', 1, '2026-10-12 12:00:00'),
  (3, 2, 2, 'dinero', 1500.0, 'BOB', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'TRF-0003', '2026-10-20', 'Aporte de la empresa', 'confirmada', 1, '2026-10-20 12:00:00'),
  (1, NULL, 2, 'dinero', 100.0, 'USD', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'TRF-0004', '2026-11-03', NULL, 'confirmada', 1, '2026-11-03 12:00:00'),
  (4, 1, NULL, 'ropa', NULL, NULL, '30 chompas y 20 frazadas', 'oficina', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2026-10-08', 'Entregado en oficina', 'confirmada', 1, '2026-10-08 12:00:00'),
  (5, 3, NULL, 'alimentos', NULL, NULL, '40 bolsas de pan', 'recojo_domicilio', 'Calle Yanacocha 15, La Paz', 'Centro', 'Casa de dos pisos, puerta azul', -16.4955, -68.1336, '2026-11-27', 'asignado', NULL, '2026-11-17', 'Recoger en la manana', 'confirmada', 1, '2026-11-17 12:00:00'),
  (6, NULL, NULL, 'insumos', NULL, NULL, '5 cajas de cuadernos y lapices', 'recojo_domicilio', 'Av. Ballivian 700, Calacoto', 'Sur', 'Edificio Torre Sol, piso 3', NULL, NULL, '2026-11-10', 'recogido', NULL, '2026-11-08', NULL, 'confirmada', 1, '2026-11-08 12:00:00'),
  (2, 4, NULL, 'insumos', NULL, NULL, '25 libros infantiles usados', 'oficina', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-12', NULL, 'confirmada', 1, '2026-11-12 12:00:00'),
  (3, 3, NULL, 'alimentos', NULL, NULL, '20 bolsas de arroz y fideo', 'recojo_domicilio', 'Av. Mariscal Santa Cruz 800, La Paz', 'Centro', NULL, NULL, NULL, '2026-11-14', 'cancelado', NULL, '2026-11-10', 'La empresa cancelo el recojo', 'confirmada', 1, '2026-11-10 12:00:00'),
  (4, 5, NULL, 'otro', NULL, NULL, 'Bolsas de basura y guantes', 'oficina', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-18', NULL, 'confirmada', 1, '2026-11-18 12:00:00'),
  (6, NULL, 3, 'dinero', 80.0, 'BOB', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'QR-0011', '2026-11-26', 'Enviada desde Quiero donar', 'pendiente', NULL, NULL),
  (5, NULL, NULL, 'ropa', NULL, NULL, '60 chompas de abrigo', 'oficina', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-26', 'Enviada desde Quiero donar', 'pendiente', NULL, NULL),
  (4, NULL, NULL, 'ropa', NULL, NULL, '15 abrigos y 10 pares de zapatos', 'recojo_domicilio', 'Av. Costanera 1200, Cota Cota', 'Sur', 'Porton verde, al lado de la tienda', NULL, NULL, '2026-12-03', 'solicitado', NULL, '2026-11-27', 'Llamar antes de ir', 'confirmada', 1, '2026-11-27 12:00:00');

-- Coordinadores que recogen las donaciones a domicilio
UPDATE donacion SET id_coordinador_recojo = 11 WHERE descripcion_especie = '40 bolsas de pan';
UPDATE donacion SET id_coordinador_recojo = 12 WHERE descripcion_especie = '5 cajas de cuadernos y lapices';

-- Bitacora (ejemplos)

INSERT INTO bitacora (id_usuario, accion, tabla_afectada, id_registro, detalle, fecha) VALUES
  (1, 'Aprobar voluntario', 'voluntario', 1, 'admin_laura aprobo a Maria Elena Quispe', '2026-09-02 09:00:00'),
  (2, 'Rechazar voluntario', 'voluntario', 8, 'admin_carlos rechazo a Andres Felipe Limachi', '2026-10-03 10:00:00'),
  (1, 'Crear actividad', 'actividad', 3, 'Se creo la actividad Entrega de canastas', '2026-11-01 14:00:00'),
  (2, 'Rechazar postulacion', 'postulacion', 6, 'Cupo de area medica completo', '2026-10-18 09:15:00');

-- Detalle por campo de esas acciones (bitacora 1 a 4, en el orden del INSERT anterior)
INSERT INTO bitacora_detalle (id_bitacora, campo, valor_anterior, valor_nuevo) VALUES
  (1, 'estado', 'pendiente', 'aprobado'),
  (2, 'estado', 'pendiente', 'rechazado'),
  (4, 'estado', 'pendiente', 'rechazada');

-- Comprobaciones rapidas (opcional)
-- SELECT * FROM vista_faltas_vigentes;   SELECT * FROM vista_cupos_actividad;   SELECT * FROM vista_bitacora_legible;
-- SELECT * FROM vista_horas_voluntario;
-- Maria Quispe debe salir con 2 actividades y 9.5 horas (4.0 + 5.5)
-- Juan Mamani: 1 actividad y 3.5 horas, Diego Condori: 1 actividad y 5.5 horas
-- (su asistencia en la actividad en curso todavia no cuenta porque no tiene hora de salida)
