import streamlit as st
from ai_service import generar_repregunta, evaluar_respuesta

st.set_page_config(page_title="Prueba Chat Básico - Entrenador IA", page_icon="💬")
st.title("💬 Chat Básico de Prueba (Streamlit + ai_service)")

ESCENARIO_PRUEBA = "Entrevista para ingresar a un club universitario de tecnología"

# 1. Inicializar la memoria del chat
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hola, bienvenido a la entrevista para el club universitario. Para empezar, cuéntame: ¿por qué quieres unirte y qué te gustaría aportar?"
        }
    ]

# Controles simples para pruebas
col1, col2 = st.columns(2)
with col1:
    if st.button("🔄 Reiniciar chat"):
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Hola, bienvenido a la entrevista para el club universitario. Para empezar, cuéntame: ¿por qué quieres unirte y qué te gustaría aportar?"
            }
        ]
        st.rerun()

with col2:
    probar_eval = st.button("📝 Evaluar última respuesta")

# 2. Mostrar el historial en pantalla
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 3. Probar la función evaluar_respuesta() sobre la última interacción
if probar_eval:
    # Buscar la última respuesta del usuario y la pregunta anterior
    ult_usuario = None
    pregunta_previa = None
    for i in range(len(st.session_state.messages) - 1, -1, -1):
        if st.session_state.messages[i]["role"] == "user":
            ult_usuario = st.session_state.messages[i]["content"]
            if i > 0 and st.session_state.messages[i - 1]["role"] == "assistant":
                pregunta_previa = st.session_state.messages[i - 1]["content"]
            break

    if not ult_usuario or not pregunta_previa:
        st.warning("Primero responde al menos una pregunta para poder evaluarla.")
    else:
        with st.spinner("Evaluando tu última respuesta..."):
            ok, feedback = evaluar_respuesta(pregunta_previa, ult_usuario, ESCENARIO_PRUEBA)
        if ok:
            st.info(f"**Resultado de `evaluar_respuesta()`:**\n\n{feedback}")
        else:
            st.error(feedback)

# 4. Entrada de chat y prueba de generar_repregunta()
prompt = st.chat_input("Escribe tu respuesta aquí...")

if prompt is not None:
    if not prompt.strip():
        st.warning("No puedes enviar una respuesta vacía. Escribe algo para continuar.")
    else:
        # Guardar y mostrar mensaje del usuario
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Llamar al cerebro de IA sin borrar el chat si hay error
        with st.chat_message("assistant"):
            with st.spinner("Pensando repregunta..."):
                ok, respuesta_ia = generar_repregunta(st.session_state.messages, ESCENARIO_PRUEBA)

            if ok:
                st.markdown(respuesta_ia)
                st.session_state.messages.append({"role": "assistant", "content": respuesta_ia})
            else:
                st.error(respuesta_ia)