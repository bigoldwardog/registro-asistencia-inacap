# Relaciones del modelo de negocio

Diagrama generado desde el diccionario físico. Cada tabla tiene una PK BIGINT propia. Las tablas técnicas de Django se documentan aparte.

```mermaid
erDiagram
    acceso_usuario {
        bigint acu_id PK
        bigint usu_id FK
        bigint rol_id FK
        bigint sed_id FK
        bigint are_id FK
    }
    ambito_permiso {
        bigint amb_id PK
        bigint rol_id FK
    }
    area_academica {
        bigint are_id PK
    }
    asistencia {
        bigint asi_id PK
        bigint ses_id FK
        bigint ast_id FK
        text asi_apellido_paterno_registrado
        text asi_apellido_materno_registrado
    }
    asistente {
        bigint ast_id PK
        text ast_nombres
        text ast_apellido_paterno
        text ast_apellido_materno
    }
    campo_plantilla {
        bigint cpl_id PK
        bigint pls_id FK
    }
    campo_sesion {
        bigint cfs_id PK
        bigint ses_id FK
    }
    configuracion_inicial {
        bigint cin_id PK
    }
    contexto_sesion {
        bigint cse_id PK
        bigint ses_id FK
        bigint sed_id FK
        bigint are_id FK
    }
    evento_auditoria {
        bigint aud_id PK
        bigint usu_id FK
    }
    firma_adicional {
        bigint fad_id PK
        bigint asi_id FK
    }
    firma_asistencia {
        bigint fir_id PK
        bigint asi_id FK
    }
    firma_devolucion {
        bigint fde_id PK
        bigint asi_id FK
    }
    firma_subsesion {
        bigint fsu_id PK
        bigint sub_id FK
        bigint asi_id FK
    }
    perfil_area {
        bigint par_id PK
        bigint acu_id FK
        bigint are_id FK
    }
    perfil_sede {
        bigint pse_id PK
        bigint acu_id FK
        bigint sed_id FK
    }
    permiso_area {
        bigint pma_id PK
        bigint amb_id FK
        bigint are_id FK
    }
    permiso_sede {
        bigint pms_id PK
        bigint amb_id FK
        bigint sed_id FK
    }
    plantilla_sesion {
        bigint pls_id PK
    }
    programacion_sesion {
        bigint prs_id PK
        bigint ses_id FK
        bigint usu_id_creador FK
        bigint usu_id_anfitrion_previsto FK
        bigint usu_id_iniciada_por FK
    }
    rol_acceso {
        bigint rol_id PK
    }
    sede_academica {
        bigint sed_id PK
    }
    sesion {
        bigint ses_id PK
        bigint pls_id FK
        bigint usu_id_anfitrion FK
    }
    subsesion {
        bigint sub_id PK
        bigint ses_id FK
        bigint pls_id FK
        bigint usu_id_creador FK
        bigint usu_id_anfitrion_previsto FK
        bigint usu_id_anfitrion FK
        bigint usu_id_iniciada_por FK
        bigint usu_id_cerrada_por FK
    }
    usuario {
        bigint usu_id PK
        text usu_nombres
        text usu_apellido_paterno
        text usu_apellido_materno
    }
    valor_sesion {
        bigint vse_id PK
        bigint cfs_id FK
    }
    valor_subsesion {
        bigint vsu_id PK
        bigint sub_id FK
    }
    usuario ||--o| acceso_usuario : "REL_001"
    rol_acceso ||--o{ acceso_usuario : "REL_002"
    sede_academica |o--o{ acceso_usuario : "REL_003"
    area_academica |o--o{ acceso_usuario : "REL_004"
    rol_acceso ||--o{ ambito_permiso : "REL_005"
    sesion ||--o{ asistencia : "REL_006"
    asistente ||--o{ asistencia : "REL_007"
    plantilla_sesion ||--o{ campo_plantilla : "REL_008"
    sesion ||--o{ campo_sesion : "REL_039"
    sesion ||--o| contexto_sesion : "REL_009"
    sede_academica ||--o{ contexto_sesion : "REL_010"
    area_academica ||--o{ contexto_sesion : "REL_011"
    usuario |o--o{ evento_auditoria : "REL_012"
    asistencia ||--o{ firma_adicional : "REL_013"
    asistencia ||--o| firma_asistencia : "REL_014"
    asistencia ||--o| firma_devolucion : "REL_015"
    subsesion ||--o{ firma_subsesion : "REL_016"
    asistencia ||--o{ firma_subsesion : "REL_017"
    acceso_usuario ||--o{ perfil_area : "REL_018"
    area_academica ||--o{ perfil_area : "REL_019"
    acceso_usuario ||--o{ perfil_sede : "REL_020"
    sede_academica ||--o{ perfil_sede : "REL_021"
    ambito_permiso ||--o{ permiso_area : "REL_022"
    area_academica ||--o{ permiso_area : "REL_023"
    ambito_permiso ||--o{ permiso_sede : "REL_024"
    sede_academica ||--o{ permiso_sede : "REL_025"
    sesion ||--o| programacion_sesion : "REL_026"
    usuario ||--o{ programacion_sesion : "REL_027"
    usuario |o--o{ programacion_sesion : "REL_028"
    usuario |o--o{ programacion_sesion : "REL_029"
    plantilla_sesion ||--o{ sesion : "REL_030"
    usuario |o--o{ sesion : "REL_031"
    sesion ||--o{ subsesion : "REL_032"
    plantilla_sesion |o--o{ subsesion : "REL_033"
    usuario ||--o{ subsesion : "REL_034"
    usuario |o--o{ subsesion : "REL_035"
    usuario |o--o{ subsesion : "REL_036"
    usuario |o--o{ subsesion : "REL_037"
    usuario |o--o{ subsesion : "REL_038"
    campo_sesion ||--o| valor_sesion : "REL_040"
    subsesion ||--o{ valor_subsesion : "REL_041"
```

Las cardinalidades muestran nulabilidad y relaciones uno a uno; las restantes UK están en el diccionario. No hay borrados en cascada.
