-- DDL de referencia generado con Django 5.2 y MySQL 8. Instalar con manage.py migrate, no ejecutar además este archivo.
--
-- Create model AmbitoPermiso
--
CREATE TABLE `ambito_permiso` (`amb_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `amb_accion` varchar(20) NOT NULL, `amb_modo_sedes` varchar(10) NOT NULL, `amb_modo_areas` varchar(10) NOT NULL);
--
-- Create model AreaAcademica
--
CREATE TABLE `area_academica` (`are_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `are_activo` bool NOT NULL, `are_nombre` varchar(120) NOT NULL);
--
-- Create model Asistentes
--
CREATE TABLE `asistente` (`ast_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `ast_activo` bool NOT NULL, `ast_rut` varchar(12) NULL, `ast_nombre` longtext NOT NULL, `ast_nombres` longtext NOT NULL, `ast_apellido_paterno` longtext NOT NULL, `ast_apellido_materno` longtext NOT NULL, `ast_telefono` longtext NOT NULL, `ast_correo` varchar(254) NOT NULL, `ast_fecha_creacion` datetime(6) NOT NULL, `ast_fecha_actualizacion` datetime(6) NOT NULL);
--
-- Create model PlantillasSesion
--
CREATE TABLE `plantilla_sesion` (`pls_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `pls_nombre` varchar(200) NOT NULL, `pls_descripcion` longtext NULL, `pls_activa` bool NOT NULL, `pls_fecha_creacion` datetime(6) NOT NULL);
--
-- Create model SedeAcademica
--
CREATE TABLE `sede_academica` (`sed_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `sed_activo` bool NOT NULL, `sed_nombre` varchar(100) NOT NULL);
--
-- Create model AccesoUsuario
--
CREATE TABLE `acceso_usuario` (`acu_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `acu_base_unica` bigint GENERATED ALWAYS AS (CASE WHEN `acu_superusuario` = 1 THEN 1 ELSE NULL END) STORED, `acu_superusuario` bool NOT NULL, `are_id` bigint NULL);
--
-- Create model Asistencias
--
CREATE TABLE `asistencia` (`asi_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `asi_nombre_registrado` longtext NOT NULL, `asi_nombres_registrados` longtext NOT NULL, `asi_apellido_paterno_registrado` longtext NOT NULL, `asi_apellido_materno_registrado` longtext NOT NULL, `asi_cargo_registrado` longtext NOT NULL, `asi_campos_participante_json` longtext NOT NULL, `asi_registro_token` varchar(36) NULL, `asi_rut_registrado` longtext NOT NULL, `asi_telefono_registrado` longtext NOT NULL, `asi_correo_registrado` longtext NOT NULL, `asi_estado` varchar(30) NOT NULL, `asi_fecha_registro` datetime(6) NOT NULL, `asi_fecha_firma` datetime(6) NULL, `ast_id` bigint NOT NULL);
--
-- Create model ConfiguracionInicial
--
CREATE TABLE `configuracion_inicial` (`cin_id` bigint NOT NULL PRIMARY KEY, `cin_completada_en` datetime(6) NULL, `cin_normalizada_en` datetime(6) NULL, CONSTRAINT `CK_CIN_CONFIGURACION_INICIAL_UNICA` CHECK (`cin_id` = 1));
--
-- Create model Firmas
--
CREATE TABLE `firma_asistencia` (`fir_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `fir_imagen` longblob NOT NULL, `fir_formato` varchar(50) NOT NULL, `fir_fecha_creacion` datetime(6) NOT NULL, `asi_id` bigint NOT NULL);
--
-- Create model FirmasDevolucion
--
CREATE TABLE `firma_devolucion` (`fde_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `fde_imagen` longblob NOT NULL, `fde_formato` varchar(50) NOT NULL, `fde_fecha_creacion` datetime(6) NOT NULL, `asi_id` bigint NOT NULL);
--
-- Create model PerfilArea
--
CREATE TABLE `perfil_area` (`par_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `acu_id` bigint NOT NULL, `are_id` bigint NOT NULL);
--
-- Add field areas to accesousuario
--
-- (no-op)
--
-- Create model PermisoArea
--
CREATE TABLE `permiso_area` (`pma_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `amb_id` bigint NOT NULL, `are_id` bigint NOT NULL);
--
-- Add field areas to ambitopermiso
--
-- (no-op)
--
-- Create model CamposPlantilla
--
CREATE TABLE `campo_plantilla` (`cpl_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `cpl_nombre` varchar(100) NOT NULL, `cpl_etiqueta` longtext NOT NULL, `cpl_tipo` varchar(30) NOT NULL, `cpl_obligatorio` bool NOT NULL, `cpl_orden` integer NOT NULL, `pls_id` bigint NOT NULL);
--
-- Create model RolAcceso
--
CREATE TABLE `rol_acceso` (`rol_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `rol_activo` bool NOT NULL, `rol_nombre` varchar(80) NOT NULL, `rol_superusuario` bool NOT NULL, `rol_consultar` varchar(8) NOT NULL, `rol_crear` varchar(8) NOT NULL, `rol_observaciones` varchar(8) NOT NULL, `rol_cerrar` varchar(8) NOT NULL, `rol_exportar` varchar(8) NOT NULL, CONSTRAINT `CK_ROL_CONSULTAR` CHECK (`rol_consultar` IN ('NINGUNA', 'PROPIAS', 'TODAS')), CONSTRAINT `CK_ROL_CREAR` CHECK (`rol_crear` IN ('NINGUNA', 'PROPIAS', 'TODAS')), CONSTRAINT `CK_ROL_OBSERVACIONES` CHECK (`rol_observaciones` IN ('NINGUNA', 'PROPIAS', 'TODAS')), CONSTRAINT `CK_ROL_CERRAR` CHECK (`rol_cerrar` IN ('NINGUNA', 'PROPIAS', 'TODAS')), CONSTRAINT `CK_ROL_EXPORTAR` CHECK (`rol_exportar` IN ('NINGUNA', 'PROPIAS', 'TODAS')));
--
-- Add field rol to ambitopermiso
--
ALTER TABLE `ambito_permiso` ADD COLUMN `rol_id` bigint NOT NULL , ADD CONSTRAINT `REL_005` FOREIGN KEY (`rol_id`) REFERENCES `rol_acceso`(`rol_id`);
--
-- Add field rol to accesousuario
--
ALTER TABLE `acceso_usuario` ADD COLUMN `rol_id` bigint NOT NULL , ADD CONSTRAINT `REL_002` FOREIGN KEY (`rol_id`) REFERENCES `rol_acceso`(`rol_id`);
--
-- Create model PermisoSede
--
CREATE TABLE `permiso_sede` (`pms_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `amb_id` bigint NOT NULL, `sed_id` bigint NOT NULL);
--
-- Create model PerfilSede
--
CREATE TABLE `perfil_sede` (`pse_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `acu_id` bigint NOT NULL, `sed_id` bigint NOT NULL);
--
-- Add field sedes to ambitopermiso
--
-- (no-op)
--
-- Add field sede to accesousuario
--
ALTER TABLE `acceso_usuario` ADD COLUMN `sed_id` bigint NULL , ADD CONSTRAINT `REL_003` FOREIGN KEY (`sed_id`) REFERENCES `sede_academica`(`sed_id`);
--
-- Add field sedes to accesousuario
--
-- (no-op)
--
-- Create model Sesiones
--
CREATE TABLE `sesion` (`ses_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `ses_activo` bool NOT NULL, `ses_nombre` longtext NOT NULL, `ses_fecha_inicio` datetime(6) NULL, `ses_fecha_cierre` datetime(6) NULL, `ses_estado` varchar(30) NOT NULL, `ses_token_qr` varchar(64) NOT NULL, `ses_fecha_creacion` datetime(6) NOT NULL, `pls_id` bigint NOT NULL);
--
-- Create model ContextoSesion
--
CREATE TABLE `contexto_sesion` (`cse_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `are_id` bigint NOT NULL, `sed_id` bigint NOT NULL, `ses_id` bigint NOT NULL);
--
-- Create model CampoSesion
--
CREATE TABLE `campo_sesion` (`cfs_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `cfs_clave` varchar(100) NOT NULL, `cfs_etiqueta` varchar(200) NOT NULL, `cfs_tipo` varchar(20) NOT NULL, `cfs_obligatorio` bool NOT NULL, `cfs_orden` smallint UNSIGNED NOT NULL CHECK (`cfs_orden` >= 0), `cfs_etapa` varchar(20) NOT NULL, `ses_id` bigint NOT NULL);
--
-- Add field sesion to asistencias
--
ALTER TABLE `asistencia` ADD COLUMN `ses_id` bigint NOT NULL , ADD CONSTRAINT `REL_006` FOREIGN KEY (`ses_id`) REFERENCES `sesion`(`ses_id`);
--
-- Create model SubSesion
--
CREATE TABLE `subsesion` (`sub_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `sub_abierta_unica` bigint GENERATED ALWAYS AS (CASE WHEN (`sub_activo` = 1 AND `sub_estado` = 'ABIERTA') THEN `ses_id` ELSE NULL END) STORED, `sub_activo` bool NOT NULL, `sub_nombre` varchar(200) NOT NULL, `sub_orden` smallint UNSIGNED NOT NULL CHECK (`sub_orden` >= 0), `sub_estado` varchar(10) NOT NULL, `sub_fecha_creacion` datetime(6) NOT NULL, `sub_fecha_inicio` datetime(6) NULL, `sub_fecha_cierre` datetime(6) NULL, `sub_firma_anfitrion` longblob NULL, `sub_datos_anfitrion_json` longtext NOT NULL, `pls_id` bigint NULL, `ses_id` bigint NOT NULL);
--
-- Create model FirmaSubSesion
--
CREATE TABLE `firma_subsesion` (`fsu_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `fsu_tipo` varchar(12) NOT NULL, `fsu_imagen` longblob NOT NULL, `fsu_fecha_creacion` datetime(6) NOT NULL, `asi_id` bigint NOT NULL, `sub_id` bigint NOT NULL);
--
-- Create model Usuarios
--
CREATE TABLE `usuario` (`usu_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `usu_nombre` longtext NOT NULL, `usu_nombres` longtext NOT NULL, `usu_apellido_paterno` longtext NOT NULL, `usu_apellido_materno` longtext NOT NULL, `usu_correo` varchar(254) NOT NULL, `usu_telefono` longtext NOT NULL, `usu_password_hash` varchar(256) NOT NULL, `usu_rol` varchar(30) NOT NULL, `usu_activo` bool NOT NULL, `usu_fecha_creacion` datetime(6) NOT NULL, CONSTRAINT `CK_USU_ROL_VALIDO` CHECK (`usu_rol` IN ('ANFITRION', 'ADMINISTRADOR')));
--
-- Add field anfitrion to subsesion
--
ALTER TABLE `subsesion` ADD COLUMN `usu_id_anfitrion` bigint NULL , ADD CONSTRAINT `REL_036` FOREIGN KEY (`usu_id_anfitrion`) REFERENCES `usuario`(`usu_id`);
--
-- Add field anfitrion_previsto to subsesion
--
ALTER TABLE `subsesion` ADD COLUMN `usu_id_anfitrion_previsto` bigint NULL , ADD CONSTRAINT `REL_035` FOREIGN KEY (`usu_id_anfitrion_previsto`) REFERENCES `usuario`(`usu_id`);
--
-- Add field cerrada_por to subsesion
--
ALTER TABLE `subsesion` ADD COLUMN `usu_id_cerrada_por` bigint NULL , ADD CONSTRAINT `REL_038` FOREIGN KEY (`usu_id_cerrada_por`) REFERENCES `usuario`(`usu_id`);
--
-- Add field creador to subsesion
--
ALTER TABLE `subsesion` ADD COLUMN `usu_id_creador` bigint NOT NULL , ADD CONSTRAINT `REL_034` FOREIGN KEY (`usu_id_creador`) REFERENCES `usuario`(`usu_id`);
--
-- Add field iniciada_por to subsesion
--
ALTER TABLE `subsesion` ADD COLUMN `usu_id_iniciada_por` bigint NULL , ADD CONSTRAINT `REL_037` FOREIGN KEY (`usu_id_iniciada_por`) REFERENCES `usuario`(`usu_id`);
--
-- Add field anfitrion to sesiones
--
ALTER TABLE `sesion` ADD COLUMN `usu_id_anfitrion` bigint NULL , ADD CONSTRAINT `REL_031` FOREIGN KEY (`usu_id_anfitrion`) REFERENCES `usuario`(`usu_id`);
--
-- Create model ProgramacionSesion
--
CREATE TABLE `programacion_sesion` (`prs_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `prs_contempla_subsesiones` bool NOT NULL, `prs_fecha_programada` datetime(6) NOT NULL, `prs_firma_anfitrion` longblob NULL, `prs_datos_anfitrion_json` longtext NOT NULL, `prs_fecha_firma` datetime(6) NULL, `ses_id` bigint NOT NULL, `usu_id_anfitrion_previsto` bigint NULL, `usu_id_creador` bigint NOT NULL, `usu_id_iniciada_por` bigint NULL);
--
-- Create model Auditoria
--
CREATE TABLE `evento_auditoria` (`aud_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `aud_accion` longtext NOT NULL, `aud_entidad` longtext NOT NULL, `aud_entidad_id` bigint NULL, `aud_datos_anteriores_json` longtext NULL, `aud_datos_nuevos_json` longtext NULL, `aud_fecha` datetime(6) NOT NULL, `usu_id` bigint NULL);
--
-- Add field usuario to accesousuario
--
ALTER TABLE `acceso_usuario` ADD COLUMN `usu_id` bigint NOT NULL , ADD CONSTRAINT `REL_001` FOREIGN KEY (`usu_id`) REFERENCES `usuario`(`usu_id`);
--
-- Create model ValorSesion
--
CREATE TABLE `valor_sesion` (`vse_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `vse_texto` longtext NULL, `vse_fecha` datetime(6) NULL, `vse_numero` numeric(24, 6) NULL, `cfs_id` bigint NOT NULL);
--
-- Create model ValorSubSesion
--
CREATE TABLE `valor_subsesion` (`vsu_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `vsu_clave` varchar(100) NOT NULL, `vsu_texto` longtext NULL, `vsu_fecha` datetime(6) NULL, `vsu_numero` numeric(24, 6) NULL, `sub_id` bigint NOT NULL);
--
-- Create model FirmasAdicionales
--
CREATE TABLE `firma_adicional` (`fad_id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `fad_tipo` varchar(30) NOT NULL, `fad_imagen` longblob NOT NULL, `fad_formato` varchar(50) NOT NULL, `fad_fecha_creacion` datetime(6) NOT NULL, `asi_id` bigint NOT NULL, CONSTRAINT `UK_FAD_ASISTENCIA_TIPO` UNIQUE (`asi_id`, `fad_tipo`));
--
-- Create constraint UK_PAR_ASOCIACION on model perfilarea
--
ALTER TABLE `perfil_area` ADD CONSTRAINT `UK_PAR_ASOCIACION` UNIQUE (`acu_id`, `are_id`);
--
-- Create constraint UK_PMA_ASOCIACION on model permisoarea
--
ALTER TABLE `permiso_area` ADD CONSTRAINT `UK_PMA_ASOCIACION` UNIQUE (`amb_id`, `are_id`);
--
-- Create constraint UK_CPL_PLANTILLA_NOMBRE on model camposplantilla
--
ALTER TABLE `campo_plantilla` ADD CONSTRAINT `UK_CPL_PLANTILLA_NOMBRE` UNIQUE (`pls_id`, `cpl_nombre`);
--
-- Create constraint UK_PMS_ASOCIACION on model permisosede
--
ALTER TABLE `permiso_sede` ADD CONSTRAINT `UK_PMS_ASOCIACION` UNIQUE (`amb_id`, `sed_id`);
--
-- Create constraint UK_PSE_ASOCIACION on model perfilsede
--
ALTER TABLE `perfil_sede` ADD CONSTRAINT `UK_PSE_ASOCIACION` UNIQUE (`acu_id`, `sed_id`);
--
-- Create constraint UK_AMB_AMBITO_UNICO_POR_ACCION on model ambitopermiso
--
ALTER TABLE `ambito_permiso` ADD CONSTRAINT `UK_AMB_AMBITO_UNICO_POR_ACCION` UNIQUE (`rol_id`, `amb_accion`);
--
-- Create constraint UK_CFS_SESION_CLAVE on model camposesion
--
ALTER TABLE `campo_sesion` ADD CONSTRAINT `UK_CFS_SESION_CLAVE` UNIQUE (`ses_id`, `cfs_clave`);
--
-- Create index IX_ASI_ESTADO on field(s) estado of model asistencias
--
CREATE INDEX `IX_ASI_ESTADO` ON `asistencia` (`asi_estado`);
--
-- Create constraint UK_ASI_SESION_ASISTENTE on model asistencias
--
ALTER TABLE `asistencia` ADD CONSTRAINT `UK_ASI_SESION_ASISTENTE` UNIQUE (`ses_id`, `ast_id`);
--
-- Create constraint CK_ASI_ESTADO_VALIDO on model asistencias
--
ALTER TABLE `asistencia` ADD CONSTRAINT `CK_ASI_ESTADO_VALIDO` CHECK (`asi_estado` IN ('PENDIENTE_FIRMA', 'FIRMADO', 'ANULADO'));
--
-- Create constraint UK_FSU_FIRMA_SUBSESION_UNICA on model firmasubsesion
--
ALTER TABLE `firma_subsesion` ADD CONSTRAINT `UK_FSU_FIRMA_SUBSESION_UNICA` UNIQUE (`sub_id`, `asi_id`, `fsu_tipo`);
--
-- Create constraint CK_FSU_TIPO_FIRMA_SUBSESION_VALIDO on model firmasubsesion
--
ALTER TABLE `firma_subsesion` ADD CONSTRAINT `CK_FSU_TIPO_FIRMA_SUBSESION_VALIDO` CHECK (`fsu_tipo` IN ('RECEPCION', 'DEVOLUCION'));
--
-- Create constraint UK_SUB_ORDEN_SUBSESION_UNICO on model subsesion
--
ALTER TABLE `subsesion` ADD CONSTRAINT `UK_SUB_ORDEN_SUBSESION_UNICO` UNIQUE (`ses_id`, `sub_orden`);
--
-- Create constraint UK_SUB_SESION_ABIERTA on model subsesion
--
ALTER TABLE `subsesion` ADD CONSTRAINT `UK_SUB_SESION_ABIERTA` UNIQUE (`sub_abierta_unica`);
--
-- Create constraint CK_SUB_ORDEN_SUBSESION_POSITIVO on model subsesion
--
ALTER TABLE `subsesion` ADD CONSTRAINT `CK_SUB_ORDEN_SUBSESION_POSITIVO` CHECK (`sub_orden` >= 1);
--
-- Create constraint CK_SUB_ESTADO_SUBSESION_COHERENTE on model subsesion
--
ALTER TABLE `subsesion` ADD CONSTRAINT `CK_SUB_ESTADO_SUBSESION_COHERENTE` CHECK (((`usu_id_anfitrion` IS NULL AND `usu_id_cerrada_por` IS NULL AND `sub_estado` = 'PROGRAMADA' AND `sub_fecha_cierre` IS NULL AND `sub_fecha_inicio` IS NULL AND `sub_firma_anfitrion` IS NULL AND `usu_id_iniciada_por` IS NULL) OR (`usu_id_anfitrion` IS NOT NULL AND `usu_id_cerrada_por` IS NULL AND `sub_estado` = 'ABIERTA' AND `sub_fecha_cierre` IS NULL AND `sub_fecha_inicio` IS NOT NULL AND `sub_firma_anfitrion` IS NOT NULL AND `usu_id_iniciada_por` IS NOT NULL) OR (`usu_id_anfitrion` IS NOT NULL AND `usu_id_cerrada_por` IS NOT NULL AND `sub_estado` = 'CERRADA' AND `sub_fecha_cierre` IS NOT NULL AND `sub_fecha_inicio` IS NOT NULL AND `sub_firma_anfitrion` IS NOT NULL AND `usu_id_iniciada_por` IS NOT NULL)));
--
-- Create index IX_SES_FECHA_INICIO on field(s) fecha_inicio of model sesiones
--
CREATE INDEX `IX_SES_FECHA_INICIO` ON `sesion` (`ses_fecha_inicio`);
--
-- Create constraint CK_SES_ESTADO_VALIDO on model sesiones
--
ALTER TABLE `sesion` ADD CONSTRAINT `CK_SES_ESTADO_VALIDO` CHECK (`ses_estado` IN ('PROGRAMADA', 'ABIERTA', 'CERRADA'));
--
-- Create index IX_AUD_FECHA on field(s) fecha of model auditoria
--
CREATE INDEX `IX_AUD_FECHA` ON `evento_auditoria` (`aud_fecha`);
--
-- Create constraint UK_ACU_SUPERUSUARIO_BASE on model accesousuario
--
ALTER TABLE `acceso_usuario` ADD CONSTRAINT `UK_ACU_SUPERUSUARIO_BASE` UNIQUE (`acu_base_unica`);
--
-- Create constraint CK_VSE_VALOR_ATOMICO on model valorsesion
--
ALTER TABLE `valor_sesion` ADD CONSTRAINT `CK_VSE_VALOR_ATOMICO` CHECK (((`vse_fecha` IS NULL AND `vse_numero` IS NULL AND `vse_texto` IS NOT NULL) OR (`vse_fecha` IS NOT NULL AND `vse_numero` IS NULL AND `vse_texto` IS NULL) OR (`vse_fecha` IS NULL AND `vse_numero` IS NOT NULL AND `vse_texto` IS NULL)));
--
-- Create constraint UK_VSU_SUBSESION_CLAVE on model valorsubsesion
--
ALTER TABLE `valor_subsesion` ADD CONSTRAINT `UK_VSU_SUBSESION_CLAVE` UNIQUE (`sub_id`, `vsu_clave`);
--
-- Create constraint CK_VSU_VALOR_ATOMICO on model valorsubsesion
--
ALTER TABLE `valor_subsesion` ADD CONSTRAINT `CK_VSU_VALOR_ATOMICO` CHECK (((`vsu_fecha` IS NULL AND `vsu_numero` IS NULL AND `vsu_texto` IS NOT NULL) OR (`vsu_fecha` IS NOT NULL AND `vsu_numero` IS NULL AND `vsu_texto` IS NULL) OR (`vsu_fecha` IS NULL AND `vsu_numero` IS NOT NULL AND `vsu_texto` IS NULL)));
ALTER TABLE `area_academica` ADD CONSTRAINT `UK_ARE_NOMBRE` UNIQUE (`are_nombre`);
ALTER TABLE `asistente` ADD CONSTRAINT `UK_AST_RUT` UNIQUE (`ast_rut`);
ALTER TABLE `plantilla_sesion` ADD CONSTRAINT `UK_PLS_NOMBRE` UNIQUE (`pls_nombre`);
ALTER TABLE `sede_academica` ADD CONSTRAINT `UK_SED_NOMBRE` UNIQUE (`sed_nombre`);
ALTER TABLE `acceso_usuario` ADD CONSTRAINT `REL_004` FOREIGN KEY (`are_id`) REFERENCES `area_academica` (`are_id`);
ALTER TABLE `asistencia` ADD CONSTRAINT `UK_ASI_REGISTRO_TOKEN` UNIQUE (`asi_registro_token`);
ALTER TABLE `asistencia` ADD CONSTRAINT `REL_007` FOREIGN KEY (`ast_id`) REFERENCES `asistente` (`ast_id`);
ALTER TABLE `firma_asistencia` ADD CONSTRAINT `UK_FIR_ASISTENCIA` UNIQUE (`asi_id`);
ALTER TABLE `firma_asistencia` ADD CONSTRAINT `REL_014` FOREIGN KEY (`asi_id`) REFERENCES `asistencia` (`asi_id`);
ALTER TABLE `firma_devolucion` ADD CONSTRAINT `UK_FDE_ASISTENCIA` UNIQUE (`asi_id`);
ALTER TABLE `firma_devolucion` ADD CONSTRAINT `REL_015` FOREIGN KEY (`asi_id`) REFERENCES `asistencia` (`asi_id`);
ALTER TABLE `perfil_area` ADD CONSTRAINT `REL_018` FOREIGN KEY (`acu_id`) REFERENCES `acceso_usuario` (`acu_id`);
ALTER TABLE `perfil_area` ADD CONSTRAINT `REL_019` FOREIGN KEY (`are_id`) REFERENCES `area_academica` (`are_id`);
ALTER TABLE `permiso_area` ADD CONSTRAINT `REL_022` FOREIGN KEY (`amb_id`) REFERENCES `ambito_permiso` (`amb_id`);
ALTER TABLE `permiso_area` ADD CONSTRAINT `REL_023` FOREIGN KEY (`are_id`) REFERENCES `area_academica` (`are_id`);
ALTER TABLE `campo_plantilla` ADD CONSTRAINT `REL_008` FOREIGN KEY (`pls_id`) REFERENCES `plantilla_sesion` (`pls_id`);
ALTER TABLE `rol_acceso` ADD CONSTRAINT `UK_ROL_NOMBRE` UNIQUE (`rol_nombre`);
ALTER TABLE `permiso_sede` ADD CONSTRAINT `REL_024` FOREIGN KEY (`amb_id`) REFERENCES `ambito_permiso` (`amb_id`);
ALTER TABLE `permiso_sede` ADD CONSTRAINT `REL_025` FOREIGN KEY (`sed_id`) REFERENCES `sede_academica` (`sed_id`);
ALTER TABLE `perfil_sede` ADD CONSTRAINT `REL_020` FOREIGN KEY (`acu_id`) REFERENCES `acceso_usuario` (`acu_id`);
ALTER TABLE `perfil_sede` ADD CONSTRAINT `REL_021` FOREIGN KEY (`sed_id`) REFERENCES `sede_academica` (`sed_id`);
ALTER TABLE `sesion` ADD CONSTRAINT `UK_SES_TOKEN_QR` UNIQUE (`ses_token_qr`);
ALTER TABLE `sesion` ADD CONSTRAINT `REL_030` FOREIGN KEY (`pls_id`) REFERENCES `plantilla_sesion` (`pls_id`);
ALTER TABLE `contexto_sesion` ADD CONSTRAINT `REL_011` FOREIGN KEY (`are_id`) REFERENCES `area_academica` (`are_id`);
ALTER TABLE `contexto_sesion` ADD CONSTRAINT `REL_010` FOREIGN KEY (`sed_id`) REFERENCES `sede_academica` (`sed_id`);
ALTER TABLE `contexto_sesion` ADD CONSTRAINT `UK_CSE_SESION` UNIQUE (`ses_id`);
ALTER TABLE `contexto_sesion` ADD CONSTRAINT `REL_009` FOREIGN KEY (`ses_id`) REFERENCES `sesion` (`ses_id`);
ALTER TABLE `campo_sesion` ADD CONSTRAINT `REL_039` FOREIGN KEY (`ses_id`) REFERENCES `sesion` (`ses_id`);
ALTER TABLE `subsesion` ADD CONSTRAINT `REL_033` FOREIGN KEY (`pls_id`) REFERENCES `plantilla_sesion` (`pls_id`);
ALTER TABLE `subsesion` ADD CONSTRAINT `REL_032` FOREIGN KEY (`ses_id`) REFERENCES `sesion` (`ses_id`);
ALTER TABLE `firma_subsesion` ADD CONSTRAINT `REL_017` FOREIGN KEY (`asi_id`) REFERENCES `asistencia` (`asi_id`);
ALTER TABLE `firma_subsesion` ADD CONSTRAINT `REL_016` FOREIGN KEY (`sub_id`) REFERENCES `subsesion` (`sub_id`);
ALTER TABLE `usuario` ADD CONSTRAINT `UK_USU_CORREO` UNIQUE (`usu_correo`);
ALTER TABLE `programacion_sesion` ADD CONSTRAINT `UK_PRS_SESION` UNIQUE (`ses_id`);
ALTER TABLE `programacion_sesion` ADD CONSTRAINT `REL_026` FOREIGN KEY (`ses_id`) REFERENCES `sesion` (`ses_id`);
ALTER TABLE `programacion_sesion` ADD CONSTRAINT `REL_028` FOREIGN KEY (`usu_id_anfitrion_previsto`) REFERENCES `usuario` (`usu_id`);
ALTER TABLE `programacion_sesion` ADD CONSTRAINT `REL_027` FOREIGN KEY (`usu_id_creador`) REFERENCES `usuario` (`usu_id`);
ALTER TABLE `programacion_sesion` ADD CONSTRAINT `REL_029` FOREIGN KEY (`usu_id_iniciada_por`) REFERENCES `usuario` (`usu_id`);
ALTER TABLE `evento_auditoria` ADD CONSTRAINT `REL_012` FOREIGN KEY (`usu_id`) REFERENCES `usuario` (`usu_id`);
ALTER TABLE `acceso_usuario` ADD CONSTRAINT `UK_ACU_USUARIO` UNIQUE (`usu_id`);
ALTER TABLE `valor_sesion` ADD CONSTRAINT `UK_VSE_CAMPO` UNIQUE (`cfs_id`);
ALTER TABLE `valor_sesion` ADD CONSTRAINT `REL_040` FOREIGN KEY (`cfs_id`) REFERENCES `campo_sesion` (`cfs_id`);
ALTER TABLE `valor_subsesion` ADD CONSTRAINT `REL_041` FOREIGN KEY (`sub_id`) REFERENCES `subsesion` (`sub_id`);
ALTER TABLE `firma_adicional` ADD CONSTRAINT `REL_013` FOREIGN KEY (`asi_id`) REFERENCES `asistencia` (`asi_id`);
