# Configuración de API Keys (Opcional)

Este sistema funciona **sin API keys** usando modelos gratuitos de OpenRouter. Sin embargo, si deseas mejorar el rendimiento y tener más opciones, puedes configurar API keys gratuitas.

## APIs Disponibles

### 1. OpenRouter (Recomendado - Funciona sin API key)
- **URL**: https://openrouter.ai/
- **Plan gratuito**: Sí, modelos completamente gratuitos disponibles
- **API Key**: Opcional (mejora los límites)
- **Cómo obtener**: 
  1. Ve a https://openrouter.ai/
  2. Crea una cuenta gratuita
  3. Ve a "Keys" en el dashboard
  4. Copia tu API key

### 2. Groq (Muy rápido)
- **URL**: https://console.groq.com/
- **Plan gratuito**: 14,400 requests/día
- **API Key**: Requerido
- **Cómo obtener**:
  1. Ve a https://console.groq.com/
  2. Crea una cuenta gratuita
  3. Ve a "API Keys"
  4. Crea una nueva API key

### 3. Together AI
- **URL**: https://together.ai/
- **Plan gratuito**: $25 de crédito gratis
- **API Key**: Requerido
- **Cómo obtener**:
  1. Ve a https://together.ai/
  2. Crea una cuenta
  3. Ve a "API Keys"
  4. Copia tu API key

### 4. Replicate
- **URL**: https://replicate.com/
- **Plan gratuito**: Limitado
- **API Key**: Requerido
- **Cómo obtener**:
  1. Ve a https://replicate.com/
  2. Crea una cuenta
  3. Ve a "Account" > "API Tokens"
  4. Crea un token

## Configuración

### Opción 1: Variables de entorno (Recomendado)

Crea un archivo `.env` en la carpeta `flask_app/`:

```env
GROQ_API_KEY=tu_groq_api_key_aqui
TOGETHER_API_KEY=tu_together_api_key_aqui
REPLICATE_API_KEY=tu_replicate_api_key_aqui
OPENROUTER_API_KEY=tu_openrouter_api_key_aqui
```

Luego instala python-dotenv:
```bash
pip install python-dotenv
```

Y agrega al inicio de `app.py`:
```python
from dotenv import load_dotenv
load_dotenv()
```

### Opción 2: Editar directamente en app.py

Puedes editar las líneas al inicio del archivo `app.py`:

```python
GROQ_API_KEY = "tu_api_key_aqui"
TOGETHER_API_KEY = "tu_api_key_aqui"
# etc...
```

## Nota Importante

**El sistema funciona completamente sin API keys** usando modelos gratuitos de OpenRouter. Las API keys son opcionales y solo mejoran el rendimiento y aumentan los límites de uso.

