-- Sistema de voluntariado y donaciones
-- Base de datos MySQL (18 tablas y 4 vistas)
-- Ejecutar este script primero y después datos_prueba.sql

DROP DATABASE IF EXISTS voluntariado_db;
CREATE DATABASE voluntariado_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE voluntariado_db;

-- Los estados son columnas ENUM
-- Las fechas TIMESTAMP las llena MySQL sola

-- Roles, usuarios y voluntarios

CREATE TABLE rol (
  id_rol INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(30) NOT NULL UNIQUE,
  panel VARCHAR(20) NOT NULL,
  activo TINYINT(1) NOT NULL DEFAULT 1,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- usuario: guarda a todas las personas (administrador, coordinador y voluntario)
-- El panel que se muestra depende de id_rol
-- id_admin_crea: el administrador que creó la cuenta, NULL si se registró sola
CREATE TABLE usuario (
  id_usuario INT AUTO_INCREMENT PRIMARY KEY,
  id_rol INT NOT NULL,
  usuario VARCHAR(40) NOT NULL UNIQUE,
  contrasena VARCHAR(255) NOT NULL,
  cedula VARCHAR(20) NOT NULL UNIQUE,
  extension_cedula VARCHAR(5) NOT NULL,
  nombres VARCHAR(60) NOT NULL,
  apellido_paterno VARCHAR(40) NOT NULL,
  apellido_materno VARCHAR(40) NULL,
  telefono VARCHAR(15) NOT NULL,
  correo VARCHAR(80) NOT NULL UNIQUE,
  activo TINYINT(1) NOT NULL DEFAULT 1,
  id_admin_crea INT NULL,
  ultimo_acceso TIMESTAMP NULL DEFAULT NULL,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (id_rol) REFERENCES rol(id_rol),
  FOREIGN KEY (id_admin_crea) REFERENCES usuario(id_usuario)
);

-- voluntario: solo lo propio del voluntario, los datos personales están en usuario
CREATE TABLE voluntario (
  id_voluntario INT AUTO_INCREMENT PRIMARY KEY,
  id_usuario INT NOT NULL UNIQUE,
  estado ENUM('pendiente', 'aprobado', 'rechazado', 'inactivo') NOT NULL DEFAULT 'pendiente',
  id_admin_aprueba INT NULL,
  fecha_nacimiento DATE NOT NULL,
  genero CHAR(1) NOT NULL,
  direccion VARCHAR(150) NOT NULL,
  ocupacion VARCHAR(80) NOT NULL,
  contacto_emergencia VARCHAR(100) NOT NULL,
  telefono_emergencia VARCHAR(15) NOT NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_aprobacion TIMESTAMP NULL DEFAULT NULL,
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
  FOREIGN KEY (id_admin_aprueba) REFERENCES usuario(id_usuario)
);

-- Documentos de coordinadores y voluntarios, los administradores no suben documentos
-- Una fila por persona, cada documento son dos columnas: el nombre del archivo
-- (NULL si no lo presentó) y si un administrador ya lo verificó
-- CI y antecedentes son obligatorios, los demás son opcionales
-- El archivo no se guarda en la base, queda en una carpeta privada
CREATE TABLE documento_usuario (
  id_usuario INT PRIMARY KEY,
  ci_archivo VARCHAR(100) NULL,
  ci_verificado TINYINT(1) NOT NULL DEFAULT 0,
  antecedentes_archivo VARCHAR(100) NULL,
  antecedentes_verificado TINYINT(1) NOT NULL DEFAULT 0,
  acuerdo_conducta_archivo VARCHAR(100) NULL,
  acuerdo_conducta_verificado TINYINT(1) NOT NULL DEFAULT 0,
  solicitud_archivo VARCHAR(100) NULL,
  solicitud_verificado TINYINT(1) NOT NULL DEFAULT 0,
  cv_archivo VARCHAR(100) NULL,
  cv_verificado TINYINT(1) NOT NULL DEFAULT 0,
  id_admin_verifica INT NULL,
  fecha_verificacion TIMESTAMP NULL DEFAULT NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
  FOREIGN KEY (id_admin_verifica) REFERENCES usuario(id_usuario)
);

-- Actividades, postulaciones y asistencia

CREATE TABLE categoria_actividad (
  id_categoria INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(40) NOT NULL UNIQUE,
  icono VARCHAR(30) NOT NULL,
  color VARCHAR(7) NOT NULL
);

CREATE TABLE lugar (
  id_lugar INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(100) NOT NULL UNIQUE,
  direccion VARCHAR(150) NOT NULL,
  macrodistrito ENUM('Cotahuma', 'Max Paredes', 'Periférica', 'San Antonio', 'Sur', 'Mallasa', 'Centro', 'Hampaturi', 'Zongo') NOT NULL,   -- el sistema es solo para La Paz
  referencia VARCHAR(150) NULL,
  activo TINYINT(1) NOT NULL DEFAULT 1,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE actividad (
  id_actividad INT AUTO_INCREMENT PRIMARY KEY,
  id_categoria INT NOT NULL,
  id_lugar INT NOT NULL,
  estado ENUM('programada', 'en_curso', 'finalizada', 'cancelada') NOT NULL DEFAULT 'programada',
  nombre VARCHAR(100) NOT NULL,
  descripcion VARCHAR(255) NOT NULL,
  fecha DATE NOT NULL,
  hora_inicio TIME NOT NULL,
  hora_fin TIME NOT NULL,
  cupo INT NOT NULL,
  imagen VARCHAR(255) NULL,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (id_categoria) REFERENCES categoria_actividad(id_categoria),
  FOREIGN KEY (id_lugar) REFERENCES lugar(id_lugar),
  CONSTRAINT chk_actividad CHECK (cupo > 0 AND hora_fin > hora_inicio)
);

-- cancelada: borrado lógico, no se usa DELETE
-- Una cancelada no ocupa cupo
CREATE TABLE postulacion (
  id_postulacion INT AUTO_INCREMENT PRIMARY KEY,
  id_voluntario INT NOT NULL,
  id_actividad INT NOT NULL,
  estado ENUM('pendiente', 'aceptada', 'rechazada', 'cancelada') NOT NULL DEFAULT 'pendiente',
  id_admin_resuelve INT NULL,   -- quién resolvió o designó la postulación
  fecha_postulacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_resolucion TIMESTAMP NULL DEFAULT NULL,
  motivo VARCHAR(255) NULL,
  observacion VARCHAR(255) NULL,
  origen ENUM('voluntario', 'administrador', 'coordinador') NOT NULL DEFAULT 'voluntario',
  UNIQUE (id_voluntario, id_actividad),
  FOREIGN KEY (id_voluntario) REFERENCES voluntario(id_voluntario),
  FOREIGN KEY (id_actividad) REFERENCES actividad(id_actividad),
  FOREIGN KEY (id_admin_resuelve) REFERENCES usuario(id_usuario)
);

-- Coordinadores de cada actividad, puede haber varios
-- Quitar a un coordinador no borra la fila, pone activo = 0
CREATE TABLE actividad_coordinador (
  id_actividad INT NOT NULL,
  id_coordinador INT NOT NULL,   -- es el id_usuario del coordinador
  activo TINYINT(1) NOT NULL DEFAULT 1,
  id_admin_asigna INT NOT NULL,
  fecha_asignacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_actividad, id_coordinador),
  FOREIGN KEY (id_actividad) REFERENCES actividad(id_actividad),
  FOREIGN KEY (id_coordinador) REFERENCES usuario(id_usuario),
  FOREIGN KEY (id_admin_asigna) REFERENCES usuario(id_usuario)
);

-- Solo se crea asistencia para postulaciones aceptadas
-- estado: presente, ausente o justificada
-- Presente: hora_entrada obligatoria, hora_salida se llena antes de finalizar
-- Ausente o justificada: sin horas, la justificada necesita observación
-- Las horas se calculan con la vista vista_horas_voluntario
CREATE TABLE asistencia (
  id_asistencia INT AUTO_INCREMENT PRIMARY KEY,
  id_postulacion INT NOT NULL UNIQUE,
  estado ENUM('presente', 'ausente', 'justificada') NOT NULL,
  hora_entrada TIME NULL,
  hora_salida TIME NULL,
  observacion VARCHAR(150) NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_postulacion) REFERENCES postulacion(id_postulacion),
  CONSTRAINT chk_asistencia CHECK (
    (estado = 'presente' AND hora_entrada IS NOT NULL
       AND (hora_salida IS NULL OR hora_salida > hora_entrada))
    OR
    (estado <> 'presente' AND hora_entrada IS NULL AND hora_salida IS NULL
       AND (estado <> 'justificada' OR observacion IS NOT NULL))
  )
);

-- Faltas, reactivaciones y evaluación de admisión

-- Historial de faltas: una fila por cada asistencia marcada ausente
-- vigente = cuenta para el límite de 5
-- justificada = el administrador la justificó, no cuenta
-- corregida = se marcó ausente por error y se corrigió a presente
-- anulada = la anuló una reactivación, no cuenta y no se borra
-- tenia_disponibilidad es solo informativa
CREATE TABLE reactivacion_voluntario (
  id_reactivacion INT AUTO_INCREMENT PRIMARY KEY,
  id_voluntario INT NOT NULL,
  id_admin INT NOT NULL,
  motivo VARCHAR(200) NOT NULL,
  estaba_inactivo TINYINT(1) NOT NULL,      -- 1 = estaba dado de baja y se reactivó, 0 = seguía activo y solo se reinició el conteo
  faltas_anuladas INT NOT NULL DEFAULT 0,
  fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_voluntario) REFERENCES voluntario(id_voluntario),
  FOREIGN KEY (id_admin) REFERENCES usuario(id_usuario)
);

CREATE TABLE falta_voluntario (
  id_falta INT AUTO_INCREMENT PRIMARY KEY,
  id_asistencia INT NOT NULL UNIQUE,
  id_voluntario INT NOT NULL,
  estado ENUM('vigente', 'justificada', 'corregida', 'anulada') NOT NULL DEFAULT 'vigente',
  tenia_disponibilidad TINYINT(1) NULL,
  id_reactivacion INT NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_asistencia) REFERENCES asistencia(id_asistencia),
  FOREIGN KEY (id_voluntario) REFERENCES voluntario(id_voluntario),
  FOREIGN KEY (id_reactivacion) REFERENCES reactivacion_voluntario(id_reactivacion)
);

-- Evaluación de admisión: una por voluntario, la hace un administrador
-- resultado_automatico lo calcula la app
-- decision_final la decide el administrador, si es distinta del automático motivo_cambio es obligatorio
CREATE TABLE evaluacion_admision (
  id_evaluacion INT AUTO_INCREMENT PRIMARY KEY,
  id_voluntario INT NOT NULL UNIQUE,
  tiene_disponibilidad TINYINT(1) NOT NULL,
  antecedentes_verificados TINYINT(1) NOT NULL,
  nivel_educativo ENUM('secundaria', 'tecnico', 'universitario', 'profesional', 'otro') NOT NULL,
  situacion_laboral ENUM('estudiante', 'trabaja', 'estudia_y_trabaja', 'sin_empleo', 'otro') NOT NULL,
  resultado_automatico ENUM('aprobar', 'rechazar') NOT NULL,
  decision_final ENUM('aprobar', 'rechazar') NOT NULL,
  motivo_cambio VARCHAR(200) NULL,
  id_admin INT NOT NULL,
  fecha_evaluacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_voluntario) REFERENCES voluntario(id_voluntario),
  FOREIGN KEY (id_admin) REFERENCES usuario(id_usuario),
  CONSTRAINT chk_evaluacion CHECK (decision_final = resultado_automatico OR motivo_cambio IS NOT NULL)
);

-- Métodos de pago, donantes y donaciones

CREATE TABLE metodo_pago (
  id_metodo_pago INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(30) NOT NULL UNIQUE,
  descripcion VARCHAR(150),
  requiere_comprobante TINYINT(1) NOT NULL DEFAULT 0,
  activo TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE donante (
  id_donante INT AUTO_INCREMENT PRIMARY KEY,
  tipo_donante ENUM('persona', 'empresa') NOT NULL,
  razon_social VARCHAR(100) NULL,
  nombres VARCHAR(60) NULL,
  apellido_paterno VARCHAR(40) NULL,
  apellido_materno VARCHAR(40) NULL,
  ci_nit VARCHAR(20) NOT NULL UNIQUE,
  correo VARCHAR(80) NOT NULL,
  telefono VARCHAR(15) NOT NULL,
  direccion VARCHAR(150) NOT NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Dinero: id_metodo_pago, monto y moneda obligatorios, lo de especie en NULL
-- Especie: descripcion_especie y modalidad_entrega obligatorios, lo de dinero en NULL
-- Recojo a domicilio: la app llena direccion_recojo, fecha_recojo y estado_recojo
-- estado_recojo empieza en solicitado, pasa a asignado cuando se elige al coordinador
-- y termina en recogido o cancelado
-- Si es oficina o es dinero esos campos quedan en NULL
-- id_coordinador_recojo: el coordinador que recoge la donación, es opcional
-- estado: las donaciones de la pantalla pública entran pendiente y un administrador
-- las confirma o rechaza
-- Las que registra un administrador entran confirmadas
-- Las rechazadas no cuentan en los reportes
-- El CHECK funciona desde MySQL 8.0.16
CREATE TABLE donacion (
  id_donacion INT AUTO_INCREMENT PRIMARY KEY,
  id_donante INT NOT NULL,
  id_actividad INT NULL,
  id_metodo_pago INT NULL,
  tipo ENUM('dinero', 'ropa', 'alimentos', 'insumos', 'otro') NOT NULL,
  monto DECIMAL(10,2) NULL,
  moneda VARCHAR(3) NULL,
  descripcion_especie VARCHAR(150) NULL,
  modalidad_entrega ENUM('oficina', 'recojo_domicilio') NULL,
  direccion_recojo VARCHAR(150) NULL,
  macrodistrito_recojo ENUM('Cotahuma', 'Max Paredes', 'Periférica', 'San Antonio', 'Sur', 'Mallasa', 'Centro', 'Hampaturi', 'Zongo') NULL,
  referencia_recojo VARCHAR(150) NULL,
  latitud_recojo DECIMAL(10,7) NULL,    -- reservadas para el mapa, todavía no se llenan
  longitud_recojo DECIMAL(10,7) NULL,
  fecha_recojo DATE NULL,
  estado_recojo ENUM('solicitado', 'asignado', 'recogido', 'cancelado') NULL,
  id_coordinador_recojo INT NULL,
  nro_comprobante VARCHAR(30) NULL,
  fecha DATE NOT NULL,
  observacion VARCHAR(150) NULL,
  estado ENUM('pendiente', 'confirmada', 'rechazada') NOT NULL DEFAULT 'pendiente',
  id_admin_confirma INT NULL,
  fecha_confirmacion TIMESTAMP NULL DEFAULT NULL,
  fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_donante) REFERENCES donante(id_donante),
  FOREIGN KEY (id_actividad) REFERENCES actividad(id_actividad),
  FOREIGN KEY (id_metodo_pago) REFERENCES metodo_pago(id_metodo_pago),
  FOREIGN KEY (id_admin_confirma) REFERENCES usuario(id_usuario),
  FOREIGN KEY (id_coordinador_recojo) REFERENCES usuario(id_usuario),
  CONSTRAINT chk_donacion CHECK (
    (tipo = 'dinero' AND id_metodo_pago IS NOT NULL AND monto IS NOT NULL AND moneda IS NOT NULL
       AND descripcion_especie IS NULL AND modalidad_entrega IS NULL)
    OR
    (tipo <> 'dinero' AND id_metodo_pago IS NULL AND monto IS NULL AND moneda IS NULL
       AND descripcion_especie IS NOT NULL AND modalidad_entrega IS NOT NULL)
  )
);

-- Bitácora

CREATE TABLE bitacora (
  id_bitacora INT AUTO_INCREMENT PRIMARY KEY,
  id_usuario INT NOT NULL,
  accion VARCHAR(50) NOT NULL,
  tabla_afectada VARCHAR(50) NOT NULL,
  id_registro INT NULL,
  detalle VARCHAR(255) NULL,
  fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

-- Detalle de la bitácora: una fila por cada campo que cambió
-- Lo escribe la app en la misma transacción del cambio
CREATE TABLE bitacora_detalle (
  id_detalle INT AUTO_INCREMENT PRIMARY KEY,
  id_bitacora INT NOT NULL,
  campo VARCHAR(60) NOT NULL,
  valor_anterior VARCHAR(255) NULL,
  valor_nuevo VARCHAR(255) NULL,
  FOREIGN KEY (id_bitacora) REFERENCES bitacora(id_bitacora)
);

-- Vista de horas de cada voluntario
-- Suma (hora_salida - hora_entrada) de las asistencias presente con salida
-- No guarda datos, se calcula en cada consulta

CREATE VIEW vista_horas_voluntario AS
SELECT v.id_voluntario,
       CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, '')) AS nombre_completo,
       COUNT(a.id_asistencia) AS actividades_realizadas,
       COALESCE(ROUND(SUM(TIME_TO_SEC(TIMEDIFF(a.hora_salida, a.hora_entrada))) / 3600, 1), 0) AS total_horas
FROM voluntario v
JOIN usuario u ON u.id_usuario = v.id_usuario
LEFT JOIN postulacion p ON p.id_voluntario = v.id_voluntario
LEFT JOIN asistencia a ON a.id_postulacion = p.id_postulacion
                      AND a.estado = 'presente' AND a.hora_salida IS NOT NULL
GROUP BY v.id_voluntario, u.nombres, u.apellido_paterno, u.apellido_materno;

-- Vista de faltas vigentes
-- Voluntarios aprobados con faltas sin justificar

CREATE VIEW vista_faltas_vigentes AS
SELECT v.id_voluntario,
       CONCAT(u.nombres, ' ', u.apellido_paterno, ' ', COALESCE(u.apellido_materno, '')) AS nombre_completo,
       u.cedula,
       COUNT(f.id_falta) AS faltas_vigentes
FROM voluntario v
JOIN usuario u ON u.id_usuario = v.id_usuario
JOIN falta_voluntario f ON f.id_voluntario = v.id_voluntario AND f.estado = 'vigente'
WHERE v.estado = 'aprobado'
GROUP BY v.id_voluntario, u.nombres, u.apellido_paterno, u.apellido_materno, u.cedula;

-- Vista de cupos de cada actividad

CREATE VIEW vista_cupos_actividad AS
SELECT a.id_actividad, a.nombre, a.fecha, a.estado, a.cupo,
       COUNT(p.id_postulacion) AS aceptados,
       a.cupo - COUNT(p.id_postulacion) AS cupos_libres
FROM actividad a
LEFT JOIN postulacion p ON p.id_actividad = a.id_actividad AND p.estado = 'aceptada'
GROUP BY a.id_actividad, a.nombre, a.fecha, a.estado, a.cupo;

-- Vista de bitácora legible
-- La bitácora con el nombre de quien hizo la acción y sus cambios en una sola columna

CREATE VIEW vista_bitacora_legible AS
SELECT b.id_bitacora, b.fecha, u.usuario, r.nombre AS rol, b.accion, b.tabla_afectada, b.id_registro, b.detalle,
       (SELECT GROUP_CONCAT(CONCAT(d.campo, ': ', COALESCE(d.valor_anterior, '(vacio)'), ' -> ',
                                   COALESCE(d.valor_nuevo, '(vacio)')) ORDER BY d.id_detalle SEPARATOR '; ')
        FROM bitacora_detalle d WHERE d.id_bitacora = b.id_bitacora) AS cambios
FROM bitacora b
JOIN usuario u ON u.id_usuario = b.id_usuario
JOIN rol r ON r.id_rol = u.id_rol;

-- Disparadores, fechas automáticas
-- Al aprobar un voluntario MySQL pone fecha_aprobacion
-- Al aceptar o rechazar una postulación pendiente MySQL pone fecha_resolucion

DELIMITER $$

CREATE TRIGGER trg_voluntario_aprobacion
BEFORE UPDATE ON voluntario
FOR EACH ROW
BEGIN
  IF NEW.estado = 'aprobado' AND OLD.estado <> 'aprobado' THEN
    SET NEW.fecha_aprobacion = CURRENT_TIMESTAMP;
  END IF;
END$$

CREATE TRIGGER trg_postulacion_resolucion
BEFORE UPDATE ON postulacion
FOR EACH ROW
BEGIN
  IF OLD.estado = 'pendiente' AND NEW.estado IN ('aceptada', 'rechazada') THEN
    SET NEW.fecha_resolucion = CURRENT_TIMESTAMP;
  END IF;
END$$

DELIMITER ;

-- Datos fijos (catálogos)

INSERT INTO rol (nombre, panel) VALUES
  ('Administrador', 'administrador'),
  ('Coordinador', 'coordinador'),
  ('Voluntario', 'voluntario');

INSERT INTO metodo_pago (nombre, descripcion, requiere_comprobante) VALUES
  ('Efectivo', 'Pago en mano', 0),
  ('Transferencia', 'Transferencia bancaria', 1),
  ('QR', 'Pago por codigo QR', 1),
  ('Tarjeta', 'Tarjeta de debito o credito', 0);

INSERT INTO categoria_actividad (nombre, icono, color) VALUES
  ('Alimentacion', 'canasta', '#E8574B'),
  ('Educacion', 'libro', '#F29C4B'),
  ('Salud', 'estetoscopio', '#4FA3C7'),
  ('Medio ambiente', 'hoja', '#5FAE6B'),
  ('Abrigo', 'abrigo', '#8E6BBF'),
  ('Recaudacion', 'corazon', '#DA291C');

-- Notas para la app
-- Cancelar una actividad programada: hacer las dos instrucciones juntas y confirmar con commit
-- UPDATE postulacion SET estado = 'cancelada' WHERE id_actividad = %s AND estado IN ('pendiente', 'aceptada');
-- UPDATE actividad SET estado = 'cancelada' WHERE id_actividad = %s;
-- Al designar un voluntario se inserta la postulación ya aceptada
-- La app debe poner fecha_resolucion = NOW() porque el disparador solo actúa
-- cuando una postulación cambia de pendiente a aceptada o rechazada
-- Faltas: cuentan las filas de falta_voluntario con estado vigente
-- Al llegar a 5 la app avisa al administrador, que decide dar de baja o reactivar con un motivo
-- La reactivación queda en reactivacion_voluntario y marca las faltas vigentes como anuladas
-- Un coordinador puede añadir voluntarios a sus actividades
-- Contraseñas: la app las guarda con bcrypt (60 caracteres)
-- Para los usuarios de prueba ejecutar una vez: python crear_claves_prueba.py
-- Edad mínima de 18 años: se valida en la app con fecha_nacimiento
-- porque MySQL no permite usar la fecha de hoy dentro de un CHECK
