import os
from dotenv import load_dotenv
from openai import OpenAI

# Cargar variables del archivo .env
load_dotenv()


def _obtener_cliente():
    api_key = os.getenv("AI_API_KEY")
    base_url = os.getenv("AI_BASE_URL", "https://api.deepseek.com")

    if not api_key or api_key == "tu_api_key_real_aqui":
        raise ValueError("No se encontró una AI_API_KEY válida en el archivo .env.")

    return OpenAI(api_key=api_key, base_url=base_url)


def generar_repregunta(historial: list, escenario: str = "Entrevista para club universitario") -> tuple[bool, str]:
    """
    Recibe el historial de mensajes [{"role": "user"/"assistant", "content": "..."}]
    y devuelve (True, pregunta_o_repregunta) o (False, mensaje_de_error).
    """
    modelo = os.getenv("AI_MODEL", "deepseek-chat")

    system_prompt = (
        f"Eres un entrevistador real realizando una entrevista para el siguiente escenario: {escenario}. "
        "Tu tarea es escuchar lo que responde el candidato y hacer UNA sola pregunta o repregunta "
        "conectada directamente con detalles específicos que acaba de mencionar. "
        "No des evaluaciones ni sermones todavía; mantén un tono natural, profesional y breve."
    )

    mensajes = [{"role": "system", "content": system_prompt}] + historial

    try:
        cliente = _obtener_cliente()
        respuesta = cliente.chat.completions.create(
            model=modelo,
            messages=mensajes,
            temperature=0.7,
        )
        texto = respuesta.choices[0].message.content.strip()
        return True, texto
    except Exception as e:
        return False, f"Error al conectar con la IA: {e}"


def evaluar_respuesta(pregunta: str, respuesta_usuario: str, escenario: str = "Entrevista para club universitario") -> tuple[bool, str]:
    """
    Evalúa una respuesta concreta del usuario revisando los 3 criterios del proyecto
    y citando fragmentos reales de lo que escribió.
    """
    modelo = os.getenv("AI_MODEL", "deepseek-chat")

    system_prompt = (
        f"Eres un entrenador de comunicación evaluando una respuesta para: {escenario}. "
        "Analiza la respuesta del candidato evaluando exactamente estos 3 puntos:\n"
        "1. Si respondió al tema.\n"
        "2. Si dio razones o hechos suficientes.\n"
        "3. Si se expresó con claridad.\n"
        "Regla obligatoria: Cita fragmentos textuales reales de la respuesta del candidato y da 2 consejos prácticos concretos."
    )

    contenido_usuario = (
        f"Pregunta realizada:\n{pregunta}\n\n"
        f"Respuesta del candidato:\n{respuesta_usuario}"
    )

    try:
        cliente = _obtener_cliente()
        respuesta = cliente.chat.completions.create(
            model=modelo,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": contenido_usuario},
            ],
            temperature=0.4,
        )
        texto = respuesta.choices[0].message.content.strip()
        return True, texto
    except Exception as e:
        return False, f"Error al evaluar con la IA: {e}"