"""The start screen: sign in, or (in local mode, with sign-in off) open a workspace."""

import streamlit as st

import auth
import storage
import ui

offer = storage.load_offer()

ui.wordmark()
ui.eyebrow("AI lead qualification for sales calls")
st.title("Know every lead before the call.")
st.write("Before each sales call, an AI assistant chats with the lead, scores how ready they are, "
         "and hands the closer a one-page brief.")

# ----- With sign-in set up: a sign-in button, or a "no access" note for an unknown account -----
if auth.is_configured():
    if not st.user.is_logged_in:
        if st.button("Sign in with Google", key="sign_in", type="primary", icon=":material/login:"):
            st.login()
        st.caption("For closers and owners. Leads do not need an account: they open the chat link they were sent.")
    else:
        st.warning(f"{st.user.email} does not have a workspace here yet. Ask the owner to add this address.",
                   title="No access", icon=":material/lock:")
        st.button("Sign out", key="sign_out", icon=":material/logout:", on_click=st.logout)
    st.stop()

# ----- Local mode: open any of the three views -----
lead, closer, owner = st.columns(3)

with lead.container(border=True, height="stretch"):
    st.subheader(":material/chat: Lead chat")
    st.write("What a lead sees when they open their link: a short chat with the AI assistant, "
             "then a call time to pick.")
    st.button("Open the lead chat", key="role_lead", type="primary", on_click=ui.set_role, args=("lead",))

with closer.container(border=True, height="stretch"):
    st.subheader(":material/support_agent: Closer")
    st.write(f"{offer.closer_name}'s workspace: today's numbers, upcoming calls with a brief for each, "
             "and the call calendar.")
    st.button("Open the closer workspace", key="role_closer", type="primary", on_click=ui.set_role, args=("closer",))

with owner.container(border=True, height="stretch"):
    st.subheader(":material/storefront: Owner")
    st.write(f"The {offer.business_name} workspace: the funnel from link click to closed deal, "
             "every chat log, the offer and the settings.")
    st.button("Open the owner workspace", key="role_owner", type="primary", on_click=ui.set_role, args=("owner",))

st.caption("Local mode: sign-in is off on this device. Set it up in Settings.")
