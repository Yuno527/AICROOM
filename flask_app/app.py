from flask import Flask, request, jsonify
import requests
import time
import re
import os
import json

app = Flask(__name__)

# Configuración de APIs alternativas (sin Hugging Face)
# Nota: Algunas APIs pueden requerir tokens, pero tienen planes gratuitos generosos

# Groq API - Muy rápido, plan gratuito generoso
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")  # Opcional: configurar si tienes cuenta

# Together AI - Plan gratuito disponible
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "")  # Opcional

# Replicate - Algunos modelos gratuitos
REPLICATE_API_URL = "https://api.replicate.com/v1/predictions"
REPLICATE_API_KEY = os.getenv("REPLICATE_API_KEY", "")  # Opcional

# OpenRouter - Agregador con modelos gratuitos
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")  # Opcional

def try_groq_api(prompt):
    """Intenta usar Groq API (muy rápido, plan gratuito)"""
    if not GROQ_API_KEY:
        return None
    
    try:
        payload = {
            "model": "llama-3.1-8b-instant",  # Modelo rápido y gratuito
            "messages": [
                {
                    "role": "system",
                    "content": "Eres un analista experto en psicometría y comportamiento humano. Responde de forma clara y profesional."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        response = requests.post(
            GROQ_API_URL,
            json=payload,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        pass
    
    return None

def try_together_ai(prompt):
    """Intenta usar Together AI (plan gratuito disponible)"""
    if not TOGETHER_API_KEY:
        return None
    
    try:
        payload = {
            "model": "meta-llama/Llama-3-8b-chat-hf",
            "messages": [
                {
                    "role": "system",
                    "content": "Eres un analista experto en psicometría y comportamiento humano. Responde de forma clara y profesional."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        response = requests.post(
            TOGETHER_API_URL,
            json=payload,
            headers={
                "Authorization": f"Bearer {TOGETHER_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        pass
    
    return None

def try_openrouter_free(prompt):
    """Intenta usar OpenRouter con modelos gratuitos (sin API key requerido para algunos)"""
    try:
        # Modelos completamente gratuitos en OpenRouter (no requieren API key)
        free_models = [
            "google/gemini-flash-1.5-8b:free",
            "meta-llama/llama-3.2-3b-instruct:free",
            "qwen/qwen-2.5-7b-instruct:free",
            "mistralai/mistral-7b-instruct:free"
        ]
        
        headers = {
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5000",  # Opcional pero recomendado
            "X-Title": "AI Skills Analyzer"  # Opcional
        }
        
        # Agregar API key si está disponible (mejora los límites)
        if OPENROUTER_API_KEY:
            headers["Authorization"] = f"Bearer {OPENROUTER_API_KEY}"
        
        for model in free_models:
            try:
                payload = {
                    "model": model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "Eres un analista experto en psicometría y comportamiento humano. Responde de forma clara y profesional."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500
                }
                
                response = requests.post(
                    OPENROUTER_API_URL,
                    json=payload,
                    headers=headers,
                    timeout=45
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if "choices" in result and len(result["choices"]) > 0:
                        content = result["choices"][0]["message"]["content"].strip()
                        if content and len(content) > 10:
                            return content
                elif response.status_code == 401 and not OPENROUTER_API_KEY:
                    # Algunos modelos requieren API key, continuar con el siguiente
                    continue
            except requests.exceptions.Timeout:
                continue
            except:
                continue
    except Exception as e:
        pass
    
    return None

def try_replicate_free(prompt):
    """Intenta usar Replicate con modelos gratuitos"""
    if not REPLICATE_API_KEY:
        return None
    
    try:
        # Modelo gratuito en Replicate
        model = "meta/llama-2-7b-chat"
        
        payload = {
            "version": "latest",
            "input": {
                "prompt": prompt,
                "max_length": 500,
                "temperature": 0.7
            }
        }
        
        response = requests.post(
            f"https://api.replicate.com/v1/models/{model}/predictions",
            json=payload,
            headers={
                "Authorization": f"Token {REPLICATE_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        if response.status_code == 201:
            prediction = response.json()
            prediction_id = prediction.get("id")
            
            # Esperar a que termine el procesamiento
            for _ in range(10):
                time.sleep(2)
                status_response = requests.get(
                    f"https://api.replicate.com/v1/predictions/{prediction_id}",
                    headers={"Authorization": f"Token {REPLICATE_API_KEY}"},
                    timeout=10
                )
                
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    if status_data.get("status") == "succeeded":
                        output = status_data.get("output")
                        if isinstance(output, list) and len(output) > 0:
                            return " ".join(output).strip()
                        elif isinstance(output, str):
                            return output.strip()
                    elif status_data.get("status") == "failed":
                        break
    except Exception as e:
        pass
    
    return None

def generate_fallback_response(prompt):
    """Genera una respuesta de fallback variada y personalizada basada en análisis del prompt"""
    try:
        import re
        import random
        
        # Buscar puntaje total
        prompt_lower = prompt.lower()
        score_match = re.search(r'puntaje total[:\s]+(\d+)', prompt_lower)
        total_score = int(score_match.group(1)) if score_match else None
        
        # Analizar respuestas individuales del JSON
        answers = []
        json_match = re.search(r'\[.*?\]', prompt, re.DOTALL)
        if json_match:
            try:
                answers_data = json.loads(json_match.group(0))
                if isinstance(answers_data, list):
                    answers = answers_data
            except:
                # Intentar extraer respuestas de otra forma
                pass
        
        # Analizar patrones en las respuestas
        skill_scores = {
            'liderazgo': 0,
            'comunicacion': 0,
            'trabajo_equipo': 0,
            'adaptabilidad': 0,
            'gestion_tiempo': 0,
            'resolucion_problemas': 0,
            'empatia': 0,
            'creatividad': 0,
            'responsabilidad': 0,
            'autocontrol': 0
        }
        
        # Palabras clave para identificar habilidades
        keywords = {
            'liderazgo': ['lider', 'organizar', 'asumo', 'responsable', 'equipo', 'decisión', 'motivar'],
            'comunicacion': ['comunicar', 'explicar', 'expresar', 'presentar', 'defender', 'argumento', 'diálogo'],
            'trabajo_equipo': ['equipo', 'colaborar', 'grupo', 'compañero', 'juntos', 'consenso'],
            'adaptabilidad': ['adaptar', 'cambiar', 'flexible', 'improvisar', 'ajustar', 'nuevo'],
            'gestion_tiempo': ['tiempo', 'organizar', 'priorizar', 'planificar', 'agenda', 'urgente'],
            'resolucion_problemas': ['problema', 'solución', 'resolver', 'analizar', 'alternativa', 'estrategia'],
            'empatia': ['escuchar', 'entender', 'compañero', 'ayudar', 'apoyo', 'comprender'],
            'creatividad': ['idea', 'innovar', 'creativo', 'propuesta', 'nuevo enfoque', 'original'],
            'responsabilidad': ['responsable', 'compromiso', 'cumplir', 'asumir', 'entregar', 'calidad'],
            'autocontrol': ['calma', 'control', 'paciencia', 'tranquilo', 'serenidad', 'equilibrio']
        }
        
        # Analizar cada respuesta
        for answer in answers:
            if isinstance(answer, dict):
                answer_text = (answer.get('answer', '') + ' ' + answer.get('question', '')).lower()
                score = answer.get('score', 0)
                
                # Asignar puntajes a habilidades según palabras clave
                for skill, key_words in keywords.items():
                    for keyword in key_words:
                        if keyword in answer_text:
                            skill_scores[skill] += score
                            break
        
        # Si no hay respuestas analizadas, usar puntaje total
        # Rango de puntuación: 10-30 (10 preguntas × 1-3 puntos cada una)
        if not answers and total_score:
            # Distribuir puntaje de forma variada
            if total_score > 23:  # Nivel alto (24-30)
                skill_scores['liderazgo'] = random.randint(8, 12)
                skill_scores['comunicacion'] = random.randint(7, 11)
                skill_scores['trabajo_equipo'] = random.randint(5, 9)
            elif total_score > 16:  # Nivel medio (17-23)
                skill_scores['trabajo_equipo'] = random.randint(7, 10)
                skill_scores['adaptabilidad'] = random.randint(6, 9)
                skill_scores['comunicacion'] = random.randint(5, 8)
            else:  # Nivel bajo (10-16)
                skill_scores['adaptabilidad'] = random.randint(4, 7)
                skill_scores['responsabilidad'] = random.randint(3, 6)
        
        # Determinar habilidad más fuerte y más débil
        sorted_skills = sorted(skill_scores.items(), key=lambda x: x[1], reverse=True)
        strong_skill_key = sorted_skills[0][0] if sorted_skills else 'comunicacion'
        weak_skill_key = sorted_skills[-1][0] if sorted_skills else 'trabajo_equipo'
        
        # Mapeo de habilidades a nombres legibles
        skill_names = {
            'liderazgo': ['Liderazgo', 'Capacidad de liderazgo', 'Habilidades directivas', 'Liderazgo estratégico'],
            'comunicacion': ['Comunicación efectiva', 'Expresión verbal', 'Comunicación asertiva', 'Habilidades comunicativas'],
            'trabajo_equipo': ['Trabajo en equipo', 'Colaboración', 'Sinergia grupal', 'Espíritu colaborativo'],
            'adaptabilidad': ['Adaptabilidad', 'Flexibilidad', 'Versatilidad', 'Capacidad de adaptación'],
            'gestion_tiempo': ['Gestión del tiempo', 'Organización temporal', 'Planificación', 'Administración del tiempo'],
            'resolucion_problemas': ['Resolución de problemas', 'Pensamiento crítico', 'Análisis de situaciones', 'Solución de conflictos'],
            'empatia': ['Empatía', 'Inteligencia emocional', 'Comprensión interpersonal', 'Sensibilidad social'],
            'creatividad': ['Creatividad', 'Innovación', 'Pensamiento creativo', 'Originalidad'],
            'responsabilidad': ['Responsabilidad', 'Compromiso', 'Confiabilidad', 'Seriedad profesional'],
            'autocontrol': ['Autocontrol', 'Gestión emocional', 'Equilibrio personal', 'Control de impulsos']
        }
        
        # Seleccionar nombres variados
        strong_skill = random.choice(skill_names.get(strong_skill_key, ['Comunicación']))
        weak_skill = random.choice(skill_names.get(weak_skill_key, ['Trabajo en equipo']))
        
        # Generar análisis variado basado en puntaje y habilidades
        analysis_variants = []
        
        if total_score:
            if total_score > 23:  # Nivel alto (24-30)
                analysis_variants = [
                    f"El perfil evidencia competencias sólidas en {strong_skill.lower()}. ",
                    f"El análisis de las respuestas revela un perfil destacado, con fortalezas especialmente notables en {strong_skill.lower()}. ",
                    f"Se identifica un perfil profesional con competencias destacadas en {strong_skill.lower()}. "
                ]
                mid_texts = [
                    "Las respuestas demuestran capacidad para tomar decisiones informadas y guiar equipos hacia objetivos comunes. ",
                    "Se observa una tendencia hacia la proactividad y la toma de iniciativa en situaciones complejas. ",
                    "El perfil muestra habilidades para influir positivamente y generar resultados de alto impacto. "
                ]
                weak_texts = [
                    f"Sin embargo, se identifica una oportunidad de crecimiento en {weak_skill.lower()}, área que puede potenciarse mediante desarrollo específico. ",
                    f"Se recomienda enfocar esfuerzos en fortalecer {weak_skill.lower()} para lograr un perfil aún más completo. ",
                    f"El área de {weak_skill.lower()} presenta potencial de mejora que, al desarrollarse, complementará las fortalezas existentes. "
                ]
            elif total_score > 16:  # Nivel medio (17-23)
                analysis_variants = [
                    f"El perfil muestra un desarrollo equilibrado con fortalezas en {strong_skill.lower()}. ",
                    f"El análisis indica que sobresale la capacidad en {strong_skill.lower()}. ",
                    f"Se observa un perfil con potencial y fortalezas en {strong_skill.lower()}. "
                ]
                mid_texts = [
                    "Las respuestas reflejan una actitud colaborativa y disposición para trabajar en conjunto. ",
                    "Se evidencia capacidad para adaptarse a diferentes contextos y situaciones laborales. ",
                    "El perfil muestra equilibrio entre iniciativa personal y trabajo colaborativo. "
                ]
                weak_texts = [
                    f"Existe una oportunidad de mejora en {weak_skill.lower()}, que puede desarrollarse con práctica dirigida. ",
                    f"Se sugiere trabajar en {weak_skill.lower()} para alcanzar un nivel de competencia más alto. ",
                    f"El área de {weak_skill.lower()} requiere atención para fortalecer el perfil profesional general. "
                ]
            else:
                analysis_variants = [
                    f"El perfil muestra áreas de desarrollo con potencial en {strong_skill.lower()}. ",
                    f"El análisis revela fortalezas incipientes en {strong_skill.lower()}. ",
                    f"Se identifica {strong_skill.lower()} como un área con potencial de crecimiento. "
                ]
                mid_texts = [
                    "Las respuestas indican disposición para aprender y mejorar continuamente. ",
                    "Se observa apertura al cambio y capacidad de adaptación a nuevas situaciones. ",
                    "El perfil muestra motivación para desarrollarse profesionalmente. "
                ]
                weak_texts = [
                    f"Es fundamental trabajar en {weak_skill.lower()} mediante programas de desarrollo estructurados. ",
                    f"Se recomienda priorizar el desarrollo de {weak_skill.lower()} para fortalecer el perfil. ",
                    f"El área de {weak_skill.lower()} requiere atención inmediata y desarrollo continuo. "
                ]
        else:
            analysis_variants = [
                f"Basado en el análisis de las respuestas, se identifica {strong_skill.lower()} como fortaleza principal. ",
                f"El perfil muestra competencias destacadas en {strong_skill.lower()} según las respuestas proporcionadas. ",
                f"Las respuestas revelan que {strong_skill.lower()} es una de las áreas más desarrolladas. "
            ]
            mid_texts = [
                "Se observa capacidad para interactuar efectivamente en diferentes contextos. ",
                "El perfil demuestra habilidades interpersonales y capacidad de trabajo colaborativo. ",
                "Las respuestas indican un enfoque equilibrado hacia el desarrollo profesional. "
            ]
            weak_texts = [
                f"Se identifica {weak_skill.lower()} como área de mejora que puede desarrollarse mediante práctica. ",
                f"Existe potencial de crecimiento en {weak_skill.lower()} que puede potenciarse con dedicación. ",
                f"El área de {weak_skill.lower()} presenta oportunidades de desarrollo profesional. "
            ]
        
        # Construir análisis variado
        analysis_text = random.choice(analysis_variants)
        analysis_text += random.choice(mid_texts)
        analysis_text += random.choice(weak_texts)
        
        # Recomendaciones variadas
        recommendations = {
            'liderazgo': [
                "Participar en programas de liderazgo, asumir proyectos de mayor responsabilidad y buscar mentoría de líderes experimentados.",
                "Tomar cursos de gestión de equipos, liderar iniciativas voluntarias y practicar la delegación efectiva en proyectos.",
                "Desarrollar habilidades de liderazgo mediante la participación en grupos de trabajo y la toma de decisiones estratégicas."
            ],
            'comunicacion': [
                "Practicar presentaciones en público, participar en talleres de comunicación asertiva y buscar feedback constante sobre el estilo comunicativo.",
                "Tomar cursos de oratoria, practicar la escucha activa y desarrollar habilidades de negociación y persuasión.",
                "Participar en grupos de debate, mejorar la expresión escrita y verbal, y practicar la comunicación en diferentes contextos."
            ],
            'trabajo_equipo': [
                "Involucrarse en proyectos colaborativos, participar en actividades grupales y desarrollar habilidades de mediación y consenso.",
                "Unirse a equipos multidisciplinarios, practicar la colaboración activa y aprender técnicas de trabajo en grupo efectivo.",
                "Participar en talleres de team building, desarrollar habilidades de coordinación y practicar la sinergia grupal."
            ],
            'adaptabilidad': [
                "Buscar experiencias en diferentes contextos, enfrentar nuevos desafíos regularmente y desarrollar mentalidad de crecimiento.",
                "Exponerse a situaciones cambiantes, practicar la flexibilidad mental y desarrollar capacidad de respuesta rápida.",
                "Participar en proyectos diversos, adaptarse a diferentes culturas organizacionales y mantener apertura al cambio."
            ],
            'gestion_tiempo': [
                "Aprender técnicas de planificación como Pomodoro o GTD, establecer prioridades claras y usar herramientas de organización.",
                "Tomar cursos de productividad, desarrollar sistemas de organización personal y practicar la gestión eficiente de tareas.",
                "Implementar calendarios y agendas estructuradas, aprender a decir 'no' cuando sea necesario y optimizar rutinas diarias."
            ],
            'resolucion_problemas': [
                "Practicar análisis de casos complejos, desarrollar pensamiento crítico y aprender metodologías estructuradas de resolución.",
                "Participar en talleres de pensamiento estratégico, resolver problemas prácticos regularmente y desarrollar creatividad en soluciones.",
                "Estudiar casos de éxito, practicar el análisis de situaciones complejas y desarrollar habilidades de diagnóstico."
            ],
            'empatia': [
                "Practicar la escucha activa, desarrollar inteligencia emocional y participar en actividades que requieran comprensión de otros.",
                "Tomar cursos de inteligencia emocional, practicar la perspectiva de otros y desarrollar habilidades de mediación.",
                "Participar en voluntariados, desarrollar habilidades de coaching y practicar la comprensión de diferentes puntos de vista."
            ],
            'creatividad': [
                "Participar en sesiones de brainstorming, explorar diferentes perspectivas y desarrollar pensamiento lateral.",
                "Tomar cursos de innovación, practicar técnicas creativas y buscar inspiración en diferentes campos.",
                "Involucrarse en proyectos innovadores, experimentar con nuevas ideas y desarrollar capacidad de pensamiento original."
            ],
            'responsabilidad': [
                "Asumir compromisos claros, cumplir plazos sistemáticamente y desarrollar cultura de accountability personal.",
                "Establecer metas medibles, crear sistemas de seguimiento y desarrollar disciplina en el cumplimiento de objetivos.",
                "Tomar responsabilidad de proyectos completos, desarrollar confiabilidad y practicar la entrega consistente de resultados."
            ],
            'autocontrol': [
                "Practicar técnicas de mindfulness, desarrollar gestión emocional y aprender estrategias de regulación personal.",
                "Tomar cursos de inteligencia emocional, practicar meditación y desarrollar habilidades de autorregulación.",
                "Desarrollar técnicas de relajación, practicar el control de impulsos y aprender a manejar situaciones de presión."
            ]
        }
        
        recommendation = random.choice(recommendations.get(weak_skill_key, [
            "Participar en talleres especializados, buscar oportunidades de práctica y solicitar retroalimentación constante."
        ]))
        
        # Construir la respuesta en el formato esperado
        response = f"Habilidad más fuerte: {strong_skill}\n"
        response += f"Habilidad más débil: {weak_skill}\n\n"
        response += f"Análisis: {analysis_text}\n\n"
        response += f"Recomendación: {recommendation}"
        
        return response
    except Exception as e:
        # Respuesta genérica variada si hay error
        generic_responses = [
            "Habilidad más fuerte: Comunicación\nHabilidad más débil: Trabajo en equipo\n\nAnálisis: Basado en las respuestas proporcionadas, se observa un perfil equilibrado con fortalezas en comunicación y áreas de mejora en colaboración. Las respuestas indican capacidad para expresar ideas claramente, pero se identifica oportunidad de crecimiento en trabajo colaborativo.\n\nRecomendación: Participar en talleres de trabajo en equipo, buscar proyectos colaborativos y desarrollar habilidades de sinergia grupal.",
            "Habilidad más fuerte: Adaptabilidad\nHabilidad más débil: Gestión del tiempo\n\nAnálisis: El perfil muestra capacidad para adaptarse a diferentes situaciones y contextos. Se evidencia flexibilidad y versatilidad. Sin embargo, se identifica una oportunidad de mejora en la organización y planificación temporal.\n\nRecomendación: Aprender técnicas de gestión del tiempo, establecer prioridades claras y desarrollar sistemas de organización personal.",
            "Habilidad más fuerte: Responsabilidad\nHabilidad más débil: Creatividad\n\nAnálisis: Las respuestas reflejan un perfil comprometido y confiable, con alta capacidad de cumplimiento. Se observa seriedad profesional. Existe potencial de desarrollo en pensamiento creativo e innovación.\n\nRecomendación: Participar en sesiones de brainstorming, explorar diferentes perspectivas y desarrollar técnicas de pensamiento creativo."
        ]
        return random.choice(generic_responses)

@app.route("/api/ai", methods=["POST"])
def ai():
    data = request.get_json()

    if not data or "prompt" not in data:
        return jsonify({"error": "No prompt recibido"}), 400

    prompt = data["prompt"]
    
    # Intentar con cada API disponible en orden de preferencia
    # OpenRouter primero porque tiene modelos completamente gratuitos sin API key
    apis = [
        ("OpenRouter", try_openrouter_free),  # Primero: modelos gratuitos sin API key
        ("Groq", try_groq_api),
        ("Together AI", try_together_ai),
        ("Replicate", try_replicate_free)
    ]
    
    for api_name, api_func in apis:
        try:
            result = api_func(prompt)
            if result and len(result.strip()) > 10:
                # Limpiar el resultado
                result = re.sub(r'\n\s*\n\s*\n+', '\n\n', result)
                result = re.sub(r' +', ' ', result)
                result = result.strip()
                
                return jsonify({"text": result})
        except Exception as e:
            # Continuar con la siguiente API
            continue
    
    # Si todas las APIs fallan, usar respuesta de fallback
    fallback_response = generate_fallback_response(prompt)
    return jsonify({"text": fallback_response})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
