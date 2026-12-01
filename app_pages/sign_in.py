"""The sign-in screen: Google sign-in when it is set up, otherwise the two demo accounts.

Leads never sign in. The small link at the bottom opens the lead simulation instead.
"""

import streamlit as st

import auth
import storage
import ui

offer = storage.load_offer()


def open_simulation() -> None:
    """Open the lead simulation for a brand-new visitor (runs when "See it as a lead" is pressed)."""
    st.session_state.role = "lead"
    st.session_state.lead_token = "new"
    st.session_state.pop("visit", None)
    st.query_params.from_dict({"lead": "new"})


with st.container(key="sign_in"):
    ui.wordmark()
    st.title("Sign in")
    st.write("An AI assistant chats with each lead, scores them, and briefs the closer before the call.")

    if auth.is_configured():
        if not st.user.is_logged_in:
            if st.button("Sign in with Google", key="google_sign_in", type="primary", width="stretch",
                         icon=":material/login:"):
                st.login()
            st.caption("For the owner and the closer. Your Google account decides which view you get.")
        else:
            st.warning(f"{st.user.email} does not have access yet. Ask the owner to add this address.",
                       title="No access", icon=":material/lock:")
            st.button("Sign out", key="sign_out", icon=":material/logout:", on_click=auth.sign_out)
    else:
        st.caption("Demo accounts, until Google sign-in is set up.")
        st.button(f"Owner · {offer.business_name}", key="demo_owner", type="primary", width="stretch",
                  icon=":material/storefront:", on_click=auth.sign_in_demo, args=("owner",))
        st.button(f"Closer · {offer.closer_name}", key="demo_closer", width="stretch",
                  icon=":material/support_agent:", on_click=auth.sign_in_demo, args=("closer",))

    st.button("See it as a lead", key="lead_link", type="tertiary", on_click=open_simulation,
              help="Opens the lead simulation. Leads do not need an account.")
