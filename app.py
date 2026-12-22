import pandas as pd
import streamlit as st
from rag import search_docs
from llm import generate_answer
from calculator import calculate_net_estate, calculate_hanafi_shares

st.set_page_config(page_title="Islamic Inheritance Legal Assistant", page_icon="⚖️", layout="wide")
st.title("⚖️ Islamic Inheritance (Mirath) Legal Assistant")
st.caption("RAG over uploaded fiqh books + Exact Hanafi Fraction Calculator. Educational tool — verify complex estates with a qualified scholar or court.")

tab_chat, tab_calc = st.tabs(["📚 Ask Inheritance Law (RAG Chat)", "🧮 Calculate Heirs & Estate"])

with tab_chat:
    st.subheader("Ask a Question From the Inheritance Books")
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("e.g., What is the share of a wife if there are two daughters?")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching uploaded books..."):
                chunks = search_docs(question)
                answer = generate_answer(question, chunks)
                st.markdown(answer)
                if chunks:
                    with st.expander("View Retrieved Book Sources"):
                        for c in chunks:
                            st.markdown(f"**{c['source']} (Page {c['page']})** — Similarity: `{c['score']:.2f}`")
                            st.caption(c["text"][:400] + ("..." if len(c["text"]) > 400 else ""))

        st.session_state.messages.append({"role": "assistant", "content": answer})

with tab_calc:
    st.subheader("Step 1: Deceased & Surviving Heirs")
    gender_deceased = st.radio("Gender of the deceased person:", ["Male", "Female"], horizontal=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        husband = st.checkbox("Husband alive?", value=False, disabled=(gender_deceased == "Male"))
        wives = st.number_input("Number of surviving wives (max 4):", 0, 4, 0, disabled=(gender_deceased == "Female"))
        father = st.checkbox("Father alive?", value=False)
        mother = st.checkbox("Mother alive?", value=False)
    with c2:
        sons = st.number_input("Number of surviving sons:", 0, 20, 0)
        daughters = st.number_input("Number of surviving daughters:", 0, 20, 0)
    with c3:
        full_brothers = st.number_input("Number of surviving full brothers:", 0, 20, 0)
        full_sisters = st.number_input("Number of surviving full sisters:", 0, 20, 0)

    st.divider()
    st.subheader("Step 2: Total Wealth & Assets of the Deceased")
    currency = st.text_input("Currency:", value="PKR")

    a1, a2, a3 = st.columns(3)
    with a1:
        bank_balance = st.number_input(f"Bank balance & cash ({currency}):", 0.0, step=1000.0)
        gold_silver = st.number_input(f"Gold, silver & jewelry value ({currency}):", 0.0, step=1000.0)
    with a2:
        land_value = st.number_input(f"Agricultural / residential land ({currency}):", 0.0, step=10000.0)
        property_value = st.number_input(f"Houses / plots / commercial property ({currency}):", 0.0, step=10000.0)
    with a3:
        other_assets = st.number_input(f"Vehicles, shares, business, other ({currency}):", 0.0, step=1000.0)

    st.subheader("Step 3: Deductions Before Distribution (Shariah Priority)")
    d1, d2, d3 = st.columns(3)
    with d1:
        funeral = st.number_input(f"1. Funeral & burial expenses ({currency}):", 0.0, step=500.0)
    with d2:
        debts = st.number_input(f"2. Outstanding debts (incl. unpaid Mahr) ({currency}):", 0.0, step=1000.0)
    with d3:
        will = st.number_input(f"3. Will / Wasiyyah (max 1/3 after debts) ({currency}):", 0.0, step=1000.0)

    if st.button("Calculate Inheritance Distribution", type="primary"):
        estate = calculate_net_estate(
            {"bank": bank_balance, "gold_silver": gold_silver, "land": land_value, "property": property_value, "other": other_assets},
            {"funeral": funeral, "debts": debts, "will": will}
        )
        result = calculate_hanafi_shares(
            {"husband": husband, "wives": wives, "father": father, "mother": mother, "sons": sons, "daughters": daughters, "full_brothers": full_brothers, "full_sisters": full_sisters},
            gender_deceased
        )

        st.markdown("### Estate Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Gross Estate", f"{estate['gross']:,.2f} {currency}")
        m2.metric("Funeral + Debts", f"{(estate['funeral'] + estate['debts']):,.2f} {currency}")
        m3.metric("Applied Will", f"{estate['applied_will']:,.2f} {currency}")
        m4.metric("Net Distributable Estate", f"{estate['net_estate']:,.2f} {currency}")

        if estate["will_capped"]:
            st.warning(f"Requested will ({estate['requested_will']:,.2f}) exceeds the 1/3 Shariah limit. Capped at {estate['max_valid_will']:,.2f} {currency}.")

        if not result["shares"]:
            st.info("No primary heirs selected. Please consult the RAG chat or a scholar for distant kindred (*Dhawil Arham*) rules.")
        else:
            rows = []
            for heir, (frac, count) in result["shares"].items():
                group_amount = float(frac) * estate["net_estate"]
                each_amount = group_amount / count if count else 0.0
                rows.append({
                    "Heir": heir,
                    "Count": count,
                    "Total Share (Fraction)": str(frac),
                    "Total Share (%)": f"{float(frac) * 100:.2f}%",
                    f"Group Amount ({currency})": f"{group_amount:,.2f}",
                    f"Per Person ({currency})": f"{each_amount:,.2f}",
                })
            st.markdown("### Exact Share Distribution")
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

            for note in result["notes"]:
                st.success(note)
            for ex in result["excluded"]:
                st.info(ex)

            heir_summary = ", ".join(result["shares"].keys())
            with st.expander("📖 Supporting References From Your Uploaded Books"):
                refs = search_docs(f"Islamic inheritance shares for {heir_summary}", top_k=3)
                if refs:
                    st.markdown(generate_answer(f"Briefly explain the legal basis for these surviving heirs: {heir_summary}.", refs))
                else:
                    st.caption("No direct excerpt matched this combination.")
