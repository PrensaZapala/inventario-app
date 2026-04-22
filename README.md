# 🗂️ Inventario Prensa y Radio

App web local y móvil para gestionar el inventario con soporte multiusuario en red WiFi. Optimizada para uso en celulares y gestión de artículos.

---

## ⚙️ Requisitos

Solo necesitás **Python 3** instalado (Windows, Linux o Mac).

Verificá que tenés Python con:
```bash
python --version
```

---

## 🚀 Instalación y Uso

1. **Instalar dependencias** (una sola vez):
```bash
pip install -r requirements.txt
```

2. **Iniciar el servidor**:
```bash
python server.py
```

3. **Acceder**:
   - **Desde la PC**: `http://localhost:5000`
   - **Desde Celular**: `http://<IP_DE_TU_PC>:5000` (la IP aparece en la terminal al iniciar).

---

## ✨ Funcionalidades Destacadas

### 📱 Optimización Móvil
- **Vista de Tarjetas por defecto**: Diseño adaptativo que prioriza la lectura en pantallas chicas.
- **Filtros Inteligentes**: Se contraen al hacer scroll para dar más espacio y se expanden con un toque.
- **Ergonomía**: Botones grandes para marcar "Presente" con el pulgar.

### 🛠️ Gestión de Datos
- **Edición en Línea**: Doble click en cualquier celda para editar (Artículos, Identificación, Precios, Fechas, Anotaciones).
- **Nuevo Artículo**: Botón "Nuevo" para agregar elementos rápidamente.
- **Papelera**: Los artículos borrados van a una papelera donde podés restaurarlos o eliminarlos permanentemente.
- **Detección de Duplicados**: Herramienta para limpiar la base de datos buscando nombres o identificaciones repetidas.

### 📤 Exportación y Fechas
- **Formato de Fechas**: Conversión automática de formatos Excel e ISO a `DD/MM/AAAA`.
- **Exportación CSV**: Descarga una copia completa de los datos para Excel.

---

## 💾 Base de Datos
Los datos se guardan en `inventario.db` (SQLite). Al primer arranque, el sistema se inicializa automáticamente con los datos de `seed_data.json`.

---

## 📁 Estructura
```
inventario-app/
├── server.py        ← Servidor Flask
├── static/          ← Interfaz (HTML/CSS/JS)
├── seed_data.json   ← Datos de inicio
├── requirements.txt ← Dependencias
└── .gitignore       ← Archivos excluidos de Git
```
