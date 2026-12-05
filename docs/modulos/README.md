# Documentación de Módulos

Este directorio contiene la documentación detallada de cada módulo del sistema RapiEntrega.

---

## 📚 Índice de Módulos

1. [config.py](01_config.md) - Configuración Central del Sistema
2. [drive_io.py](02_drive_io.md) - Interacción con Google Drive
3. [limpieza.py](03_limpieza.md) - Lógica de Limpieza y Transformación
4. [auditoria.py](04_auditoria.md) - Validación y Reportes de Auditoría

---

## 🎯 Convenciones de Documentación

Cada módulo se documenta con la siguiente estructura:

### 1. Propósito
Descripción breve de la responsabilidad del módulo

### 2. Dependencias
Librerías externas e imports internos

### 3. Funciones Públicas
API expuesta para otros módulos

### 4. Funciones Privadas
Utilidades internas (prefijo `_`)

### 5. Ejemplos de Uso
Casos prácticos con código

### 6. Notas Técnicas
Decisiones de implementación, edge cases, limitaciones

---

## 🔗 Mapa de Dependencias entre Módulos

```
config.py  (sin dependencias internas)
   ↓
drive_io.py  (importa config)
   ↓
limpieza.py  (importa config)
   ↓
auditoria.py  (importa config, limpieza)
   ↓
main.py / diagnostico.py  (importan todos)
```

---

**Volver a:** [README Principal](../../README.md)