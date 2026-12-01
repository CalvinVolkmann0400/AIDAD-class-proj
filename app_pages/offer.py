"""Owner: view and edit the offer file (offer.json) that the AI answers from and the social post shows."""

import streamlit as st

import storage
from models import Offer

offer = storage.load_offer()

st.caption(f"The AI may only answer the lead's questions from this file. If the answer is not here, it says "
           f"{offer.closer_name} will cover it on the call. Change the file and the AI's answers change.")

left, right = st.columns([3, 2], gap="large")

with left, st.form("offer_form", border=False):
    business_name = st.text_input("Business name", offer.business_name)
    closer_name = st.text_input("Closer name", offer.closer_name)
    offer_name = st.text_input("Offer name", offer.offer_name)
    who_it_is_for = st.text_input("Who it is for", offer.who_it_is_for)
    included = st.text_area("What is included (one item per line)", "\n".join(offer.included), height=140)
    price, length = st.columns(2)
    price_text = price.text_input("Price, as the AI says it", offer.price)
    length_text = length.text_input("Length", offer.length)
    price_amount = st.number_input("Full price in dollars (for revenue closed on the Overview)", min_value=0,
                                   value=int(offer.price_amount), step=100)
    social_post = st.text_area("The social post the lead taps (lead simulation)", offer.social_post, height=110)
    if st.form_submit_button("Save offer", type="primary", icon=":material/save:"):
        storage.save_offer(Offer(
            business_name=business_name, closer_name=closer_name, offer_name=offer_name,
            who_it_is_for=who_it_is_for, price=price_text, length=length_text,
            included=[line.strip() for line in included.splitlines() if line.strip()],
            price_amount=int(price_amount), social_post=social_post.strip(),
        ))
        st.toast("Offer saved. New AI answers will use it.")
        st.rerun()

with right:
    st.markdown("**The file the AI reads: `offer.json`**")
    st.json(offer.model_dump())
