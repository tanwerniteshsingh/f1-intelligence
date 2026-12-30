
import streamlit as st

from app.chatbot.chatbot import ask_f1_question


def show_ai_race_engineer():

    st.title("AI RACE ENGINEER")

    st.caption(
        "Ask questions about Formula 1 history, "
        "drivers, constructors and race statistics."
    )

    # Initialise chat history
    if "ai_chat_history" not in st.session_state:
        st.session_state.ai_chat_history = []

    # Display previous messages
    for message in st.session_state.ai_chat_history:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            # Display generated SQL when available
            if message.get("sql"):

                with st.expander("VIEW GENERATED SQL"):
                    st.code(message["sql"], language="sql")

    # Chat input
    question = st.chat_input(
        "Ask your F1 Race Engineer a question..."
    )

    if question:

        # Save and display user question
        st.session_state.ai_chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        # Generate chatbot response
        with st.chat_message("assistant"):

            with st.spinner("ANALYSING RACE DATA..."):

                try:
                    response = ask_f1_question(question)

                except Exception:
                    response = {
                        "success": False,
                        "error": "Something went wrong. Please try again."
                    }

            if response["success"]:

                answer = response["answer"]
                sql = response.get("sql")

                st.markdown(answer)

                if sql:
                    with st.expander("VIEW GENERATED SQL"):
                        st.code(sql, language="sql")

            else:

                answer = (
                    "I couldn't process that question. "
                    + response.get(
                        "error",
                        "Please try asking another question."
                    )
                )

                sql = response.get("sql")

                st.error(answer)

                if sql:
                    with st.expander("VIEW GENERATED SQL"):
                        st.code(sql, language="sql")

            # Save assistant response
            st.session_state.ai_chat_history.append({
                "role": "assistant",
                "content": answer,
                "sql": sql
            })
