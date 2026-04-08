import streamlit as st
import json
from DemoTask import extract_all_field_names, convert_full, convert_selected

st.set_page_config(page_title="DataBridge · XML → JSON", page_icon="⇄", layout="wide")

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
if "all_fields"      not in st.session_state: st.session_state.all_fields      = []
if "result"          not in st.session_state: st.session_state.result          = None
if "mode_used"       not in st.session_state: st.session_state.mode_used       = None
if "xml_bytes"       not in st.session_state: st.session_state.xml_bytes       = None
if "file_name"       not in st.session_state: st.session_state.file_name       = ""


# ─────────────────────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────────────────────
st.title("⇄ DataBridge")
st.caption("XML → JSON Converter")
st.divider()


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Controls")

    # ── Step 1: Upload ────────────────────────────────────────────────────────
    uploaded_file = st.file_uploader("Upload XML file", type=["xml"])

    if uploaded_file:
        xml_bytes = uploaded_file.getvalue()

        # Only re-scan fields if a new file was uploaded
        if uploaded_file.name != st.session_state.file_name:
            with st.spinner("Reading fields…"):
                st.session_state.all_fields = extract_all_field_names(xml_bytes)
                st.session_state.xml_bytes  = xml_bytes
                st.session_state.file_name  = uploaded_file.name
                st.session_state.result     = None   # clear old result

        size_kb = round(len(xml_bytes) / 1024, 1)
        st.caption(f"📄 {uploaded_file.name} · {size_kb} KB · {len(st.session_state.all_fields)} fields found")

    # ── Step 2: Mode ──────────────────────────────────────────────────────────
    st.divider()
    mode = st.radio(
        "Output mode",
        ["Full JSON", "Business Summary"],
        help="Full JSON = everything. Business Summary = only the fields you pick below.",
    )

    # ── Step 3: Field picker (only shown in Business Summary mode) ────────────
    selected_fields = []
    if mode == "Business Summary":
        st.divider()
        st.subheader("Pick fields")

        if not st.session_state.all_fields:
            st.info("Upload a file first to see available fields.")
        else:
            # Search box to filter the long list
            search = st.text_input("Search fields", placeholder="e.g. TKT, REVENUE…")
            visible_fields = [
                f for f in st.session_state.all_fields
                if search.lower() in f.lower()
            ] if search else st.session_state.all_fields

            st.caption(f"Showing {len(visible_fields)} of {len(st.session_state.all_fields)} fields")

            # Select All / Clear All buttons
            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("Select all", use_container_width=True):
                    for f in visible_fields:
                        st.session_state[f"field_{f}"] = True
            with col_b:
                if st.button("Clear all", use_container_width=True):
                    for f in visible_fields:
                        st.session_state[f"field_{f}"] = False

            # One checkbox per field
            for field in visible_fields:
                key = f"field_{field}"
                if key not in st.session_state:
                    st.session_state[key] = False
                if st.checkbox(field, key=key):
                    selected_fields.append(field)

            if selected_fields:
                st.caption(f"✓ {len(selected_fields)} fields selected")

    # ── Step 4: Convert button ────────────────────────────────────────────────
    st.divider()
    can_convert = (
        uploaded_file is not None
        and (mode == "Full JSON" or len(selected_fields) > 0)
    )

    if mode == "Business Summary" and uploaded_file and len(selected_fields) == 0:
        st.warning("Select at least one field to convert.")

    convert_clicked = st.button(
        "Convert →",
        disabled=not can_convert,
        use_container_width=True,
        type="primary",
    )

    if convert_clicked:
        with st.spinner("Converting…"):
            if mode == "Full JSON":
                st.session_state.result = convert_full(st.session_state.xml_bytes)
            else:
                st.session_state.result = convert_selected(
                    st.session_state.xml_bytes,
                    selected_fields,
                )
            st.session_state.mode_used = mode
        st.success("Done!")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN AREA
# ─────────────────────────────────────────────────────────────────────────────
if st.session_state.result is None:
    st.info("Upload an XML file and press **Convert →** to get started.")

else:
    result   = st.session_state.result
    json_str = json.dumps(result, indent=2, ensure_ascii=False)

    st.subheader(f"Output · {st.session_state.mode_used}")

    st.download_button(
        label="↓ Download JSON",
        data=json_str,
        file_name=f"output_{st.session_state.mode_used.lower().replace(' ', '_')}.json",
        mime="application/json",
    )

    tab_viewer, tab_raw = st.tabs(["JSON Viewer", "Raw Text"])

    with tab_viewer:
        st.json(result)

    with tab_raw:
        query = st.text_input("Filter lines", placeholder="Type to search…")
        lines = json_str.splitlines()
        if query:
            lines = [l for l in lines if query.lower() in l.lower()]
            st.caption(f"{len(lines)} matching lines")
        st.code("\n".join(lines), language="json")