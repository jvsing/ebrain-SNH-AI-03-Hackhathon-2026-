"""Coming Soon (SCR-024): one component and one data list. Text only: no controls, data, calls or dates."""

from dataclasses import dataclass

import streamlit as st

from ebrain.web.ui.common import Context, header

STATUS = "◌ **Coming in an upcoming MVP.** Sorry, it is not in this release."


@dataclass(frozen=True)
class Feature:
    group: str
    name: str
    does: str
    example: str
    expect: str
    why: str


TEAMS = "Teams and organizations"
ACCOUNT = "Sign-in and intelligence"
SOURCES = "Bringing knowledge in and out"
AGENTS = "Agents and web assistants"
EXPLORE = "Exploring knowledge"
SAFETY = "Safety and operations"

FEATURES: tuple[Feature, ...] = (
    Feature(
        TEAMS,
        "Organization workspaces",
        "A shared workspace for a team, kept apart from each person's private Personal workspace.",
        "A support team keeps one current refund policy that every member's agent can ask about.",
        "Projects that members see only when they have been given access.",
        "This release gives each person one private Personal workspace only, so that isolation can be kept simple "
        "enough to verify.",
    ),
    Feature(
        TEAMS,
        "Member roles and permissions",
        "Owners, administrators and members, with separate read and write access for each project.",
        "A contractor can read the payments project but cannot add to it or see other projects.",
        "Access that is checked on every request and stops when it is removed.",
        "Roles only make sense with organizations, which are not part of this release.",
    ),
    Feature(
        TEAMS,
        "Invitations",
        "Invite a colleague by a verified identity; they choose to accept or decline.",
        "A lead invites a new engineer, who accepts and finds only the projects granted to them.",
        "No signal about whether an account exists before an invitation is accepted.",
        "There is nothing to invite anyone into until organizations exist.",
    ),
    Feature(
        TEAMS,
        "Sealed-project recovery",
        "Lets a designated person recover a project that was sealed because nobody was left to manage it.",
        "The only manager of a project leaves; the person named in advance takes over deliberately.",
        "No automatic takeover and no silent transfer of access.",
        "It depends on organizations, roles and designations, none of which are built.",
    ),
    Feature(
        TEAMS,
        "Organization knowledge sharing",
        "Copy selected facts from one workspace to another after you have previewed exactly what leaves.",
        "You share a test strategy with your team while your private debugging note stays private.",
        "A preview first, an explicit confirmation, and no live link back into your private workspace.",
        "A safe share needs a second workspace, two-sided permission checks and sanitizing that are not built.",
    ),
    Feature(
        ACCOUNT,
        "Google sign-in",
        "Sign in with a Google account as an alternative to GitHub.",
        "A designer without a GitHub account signs in with their work Google account.",
        "The same session checks and sign-out behaviour as GitHub sign-in.",
        "Only the GitHub identity rule is in scope for security verification in this release.",
    ),
    Feature(
        ACCOUNT,
        "Bring your own key (BYOK)",
        "Use your own AI provider key for processing that E-BRAIN would otherwise leave to your agent.",
        "You add a provider key so a pasted meeting note can be processed without opening an agent.",
        "A write-only key field, a clear statement of what the key is used for, and deletion at any time.",
        "Handling other people's keys safely needs secret storage and checks that are not built.",
    ),
    Feature(
        ACCOUNT,
        "Background AI processing",
        "Queued work that processes submitted material while you are away.",
        "You upload a long incident log in the evening and review the proposed claims the next morning.",
        "Visible job states, including waiting and failed, never invented progress.",
        "This release processes each submission immediately and runs no AI on the server and no background jobs.",
    ),
    Feature(
        SOURCES,
        "Repository attachment",
        "Attach a code repository and preview what would be imported before anything is stored.",
        "You attach a service's repository and exclude a folder that holds local test data.",
        "A preview listing what is imported, skipped as secret, excluded or too large.",
        "The scanning, batching and secret screening it needs are not built.",
    ),
    Feature(
        SOURCES,
        "Advanced import and export",
        "Import chat summaries and transcripts with review, and export your workspace in a portable form.",
        "You paste a summary of a long chat, correct the proposed claims, then approve them.",
        "Nothing imported would count as verified just because it was imported.",
        "Only the structured Add Memory form and agent submission are in scope; no claimed automatic extraction.",
    ),
    Feature(
        SOURCES,
        "Automatic synchronization",
        "Keeps attached sources up to date without re-submitting them by hand.",
        "A changed configuration file is noticed and proposed as an update with its commit as the source.",
        "Clear last-synced information and a way to stop it.",
        "It needs repository attachment and background processing, which are not built.",
    ),
    Feature(
        SOURCES,
        "Automatic session capture",
        "With your opt-in, records agent sessions for a chosen project without manual submission.",
        "After a coding session, the decisions made are proposed as memories for that project.",
        "Off until you turn it on, limited in scope, with secrets filtered and duplicates ignored.",
        "It was planned as a stretch item and has not been completed.",
    ),
    Feature(
        AGENTS,
        "Claude Web",
        "Use your E-BRAIN memory from Claude in the browser.",
        "In a web chat you ask for the current deployment rule and get it with its status.",
        "Limits that depend on your plan would be stated plainly.",
        "Remote connectors are deferred; this release plans a local bridge for coding agents only.",
    ),
    Feature(
        AGENTS,
        "ChatGPT Web",
        "Use your E-BRAIN memory from ChatGPT in the browser.",
        "You bring accepted project context into a planning conversation instead of retyping it.",
        "Limits that depend on your plan would be stated plainly.",
        "Remote connectors are deferred; this release plans a local bridge for coding agents only.",
    ),
    Feature(
        AGENTS,
        "Connection list and last activity",
        "Shows each connected device or agent, when it was last active, and lets you revoke it.",
        "You notice an old laptop in the list and revoke its connection.",
        "Connected and currently active shown as two different facts.",
        "It was planned as a stretch item and has not been completed.",
    ),
    Feature(
        EXPLORE,
        "Advanced knowledge organization",
        "Groups stored knowledge into clusters from its own subjects and relations, with an Unclassified group.",
        "Billing facts gather together without anyone creating a billing folder.",
        "No fixed categories and no invented groups.",
        "It was planned as a stretch item and has not been completed.",
    ),
    Feature(
        EXPLORE,
        "Structured 2D Knowledge Map",
        "A flat, orderly view of knowledge and how it connects, beside the 3D Memory Mesh.",
        "You trace which decisions depend on a database version, level by level.",
        "The same stored records as the Mesh, laid out for reading.",
        "This release concentrates on a minimal 3D Mesh; the 2D map is not designed into it.",
    ),
    Feature(
        EXPLORE,
        "Semantic vector search",
        "Finds memories by meaning, not only by matching words.",
        "Asking about 'time off' also finds the record that says 'leave policy'.",
        "A label showing which retrieval mode produced an answer, with the same permission checks.",
        "Retrieval in this release is keyword only; embeddings and their key handling are not built.",
    ),
    Feature(
        SAFETY,
        "Advanced backup and restore",
        "Backups with restore that re-applies earlier forgets, so removed content does not return.",
        "After a database failure, your workspace is restored and forgotten notes stay forgotten.",
        "Honest statements about what a restore can and cannot bring back.",
        "A safe restore needs a separate forget ledger and rehearsals that have not been done.",
    ),
)


def feature_card(feature: Feature) -> None:
    """The one Coming Soon component."""
    with st.container(border=True):
        st.markdown(f"**{feature.name}**")
        st.markdown(STATUS)
        st.markdown(
            f"**What it will do:** {feature.does}\n\n"
            f"**Example:** {feature.example}\n\n"
            f"**What to expect:** {feature.expect}\n\n"
            f"**Why it is not available:** {feature.why}"
        )


def render(ctx: Context) -> None:
    header("Coming soon", subtitle="Planned capabilities · nothing on this page does anything")
    st.markdown("These are not available. The descriptions are intentions, and nothing on this page does anything.")
    for group in dict.fromkeys(f.group for f in FEATURES):
        st.subheader(group)
        for feature in FEATURES:
            if feature.group == group:
                feature_card(feature)
