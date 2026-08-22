
import streamlit as st

from src.manual_rag_service import (
    AeroAssistAnswer,
    ask_aeroassist,
)


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AeroAssist",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ============================================================
# SESSION STATE
# ============================================================

if "last_question" not in st.session_state:
    st.session_state.last_question = None

if "last_result" not in st.session_state:
    st.session_state.last_result = None


# ============================================================
# CSS
# ============================================================

st.markdown(
    """
    <style>

    /* Main page */

    .stApp {
        background:
            radial-gradient(
                circle at 50% -10%,
                rgba(65, 120, 200, 0.10),
                transparent 32%
            );
    }

    .block-container {
        max-width: 1080px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }


    /* Hide unnecessary Streamlit UI */

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    [data-testid="stSidebar"] {
        display: none;
    }


    /* Text input */

    [data-testid="stTextInput"] input {
        min-height: 56px;
        border-radius: 14px;
        font-size: 1rem;
        padding-left: 18px;
        border:
            1px solid rgba(120, 130, 150, 0.30);
        transition: 0.2s ease;
    }

    [data-testid="stTextInput"] input:focus {
        border:
            1px solid rgba(55, 120, 210, 0.75);

        box-shadow:
            0 0 0 3px rgba(55, 120, 210, 0.08);
    }


    /* Buttons */

    .stButton > button,
    .stFormSubmitButton > button {
        min-height: 48px;
        border-radius: 12px;
        font-weight: 600;
        transition: 0.2s ease;
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        transform: translateY(-1px);
    }


    /* Container cards */

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 16px;
    }


    /* Expander */

    [data-testid="stExpander"] {
        border-radius: 12px;
        overflow: hidden;
    }


    /* Make captions cleaner */

    [data-testid="stCaptionContainer"] {
        opacity: 0.72;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# HELPERS
# ============================================================


def create_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str:

    if page_start is None:
        return "N/A"

    if (
        page_end is None
        or page_start == page_end
    ):
        return str(page_start)

    return f"{page_start}–{page_end}"


def display_source(
    source,
    index: int,
) -> None:

    page_label = create_page_label(
        source.page_start,
        source.page_end,
    )

    with st.container(
        border=True
    ):

        col1, col2, col3, col4, col5 = st.columns(
            [2.2, 1, 1.2, 1, 1]
        )

        with col1:
            st.markdown(
                f"**📄 {source.file_name}**"
            )

        with col2:
            st.caption("MANUAL")
            st.write(
                source.manual_type
                or "N/A"
            )

        with col3:
            st.caption("ATA")
            st.write(
                source.ata_code
                or "N/A"
            )

        with col4:
            st.caption("PAGE")
            st.write(
                page_label
            )

        with col5:
            st.caption("SCORE")
            st.write(
                f"{source.final_score:.3f}"
            )

        if source.system_name:
            st.caption(
                f"System: {source.system_name}"
            )

        if source.chunk_text:

            with st.expander(
                "Manual text"
            ):
                st.write(
                    source.chunk_text
                )


def display_result(
    result: AeroAssistAnswer,
) -> None:


    # --------------------------------------------------------
    # ANSWER
    # --------------------------------------------------------

    st.markdown(
        "### AeroAssist Answer"
    )

    with st.container(
        border=True
    ):

        st.markdown(
            result.answer
        )

    if not result.has_reliable_source:

        st.warning(
            "No sufficiently reliable information "
            "was found in the available technical manuals."
        )

        return

    # --------------------------------------------------------
    # SOURCES
    # --------------------------------------------------------

    if result.sources:

        st.write("")
        st.write("")

        source_title_col, source_info_col = (
            st.columns(
                [3, 2]
            )
        )

        with source_title_col:

            st.markdown(
                "### Sources"
            )

        with source_info_col:

            st.caption(
                "References used to generate the answer"
            )

        for index, source in enumerate(
            result.sources,
            start=1,
        ):

            display_source(
                source,
                index,
            )


# ============================================================
# HEADER
# ============================================================

top_left, top_right = st.columns(
    [4, 1]
)

with top_left:

    st.markdown(
        "# ✈️ AeroAssist"
    )

    st.caption(
        "Aircraft Technical Manual Assistant"
    )

with top_right:

    st.write("")
    st.write("")

    if st.session_state.last_result:

        if st.button(
            "New Search",
            use_container_width=True,
        ):

            st.session_state.last_question = None
            st.session_state.last_result = None

            st.rerun()


st.divider()


# ============================================================
# HERO
# ============================================================

st.write("")
st.write("")

hero_left, hero_center, hero_right = (
    st.columns(
        [1, 7, 1]
    )
)

with hero_center:

    st.markdown(
        "<h1 style='text-align:center; font-size:2.5rem;'>"
        "Search aircraft technical information"
        "</h1>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<p style='text-align:center; opacity:0.65; "
        "font-size:1.05rem; margin-bottom:2rem;'>"
        "Ask a technical question and AeroAssist will search "
        "the available aircraft manuals and return a "
        "source-grounded answer."
        "</p>",
        unsafe_allow_html=True,
    )


# ============================================================
# SEARCH AREA
# ============================================================

search_outer_left, search_center, search_outer_right = (
    st.columns(
        [1, 7, 1]
    )
)

with search_center:

    with st.container(
        border=True
    ):

        st.write("")

        with st.form(
            "question_form",
            clear_on_submit=False,
        ):

            question = st.text_input(
                "Technical question",
                placeholder=(
                    "Ask something about the aircraft technical manuals..."
                ),
                label_visibility="collapsed",
            )

            search_left, search_button = (
                st.columns(
                    [5, 1]
                )
            )

            with search_left:

                st.caption(
                    "Searches the indexed technical manual database."
                )

            with search_button:

                submitted = (
                    st.form_submit_button(
                        "Search",
                        use_container_width=True,
                        type="primary",
                    )
                )

        st.write("")


# ============================================================
# PROCESS QUESTION
# ============================================================

if submitted:

    cleaned_question = (
        question.strip()
    )

    if not cleaned_question:

        st.warning(
            "Please enter a technical question."
        )

    else:

        st.session_state.last_question = (
            cleaned_question
        )

        st.session_state.last_result = None

        try:

            with st.spinner(
                "Searching technical manuals..."
            ):

                result = ask_aeroassist(
                    cleaned_question
                )

        except Exception as error:

            st.error(
                "AeroAssist could not process "
                "the request."
            )

            with st.expander(
                "Technical error details"
            ):

                st.exception(
                    error
                )

        else:

            st.session_state.last_result = (
                result
            )

            st.rerun()


# ============================================================
# RESULT AREA
# ============================================================

if (
    st.session_state.last_question
    and st.session_state.last_result
):

    st.write("")
    st.write("")
    st.write("")

    st.caption(
        "YOUR QUESTION"
    )

    st.markdown(
        f"## {st.session_state.last_question}"
    )

    st.write("")

    display_result(
        st.session_state.last_result
    )


# ============================================================
# EMPTY STATE
# ============================================================

elif not st.session_state.last_result:

    st.write("")
    st.write("")
    st.write("")

    empty_left, empty_center, empty_right = (
        st.columns(
            [1, 7, 1]
        )
    )

    with empty_center:

        st.caption(
            "EXAMPLE QUESTIONS"
        )

        col1, col2, col3 = st.columns(
            3
        )

        with col1:

            with st.container(
                border=True
            ):

                st.markdown(
                    "**Aircraft Systems**"
                )

                st.caption(
                    "What are the main functions "
                    "of the aircraft fuel system?"
                )

        with col2:

            with st.container(
                border=True
            ):

                st.markdown(
                    "**System Purpose**"
                )

                st.caption(
                    "What is the purpose of the "
                    "Auxiliary Power Unit?"
                )

        with col3:

            with st.container(
                border=True
            ):

                st.markdown(
                    "**Technical Data**"
                )

                st.caption(
                    "Where can I find information "
                    "about fuel system components?"
                )


# ============================================================
# FOOTER
# ============================================================

st.write("")
st.write("")
st.write("")

st.divider()

footer_left, footer_right = st.columns(
    [4, 1]
)

with footer_left:

    st.caption(
        "AeroAssist · Engineering information retrieval prototype"
    )

with footer_right:

    st.caption(
        "v1.0"
    )