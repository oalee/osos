"""Private editor rollout and the invite/account boundary."""
from dataclasses import dataclass

import auth

NAMES = ("dead_end_proposals", "reviewers", "notifications", "email_digest", "ai_review", "latex_import", "latex_write", "project_start", "project_join", "part_maintainers", "assistant_drafts", "owner_invites", "paper_reports", "journeys", "git_guide", "farsi_texts", "co_writers", "inbox", "inbox_decisions", "inbox_invites", "inbox_invited", "paragraph_comments", "mentions",
         "issue_lists", "forge_bridge", "assignments", "proposal_links", "paragraph_restore",
         "public_waiting_count", "review_requests", "profile_credits", "error_pilot", "reader_reports", "public_discussion", "moderation",
         "review_session", "paper_release", "release_status", "follow_inbox", "following", "record_watch", "record_new_slots",
         "record_merge", "record_adopt", "record_links", "rich_carets", "sentence_review",
         "proposal_checks", "proposal_pages", "proposal_rounds", "proposal_comments", "proposal_inbox", "record_proposals", "public_copies",
         "public_live", "copy_updates", "open_copies", "own_paper_from_this", "platform_proposals",
         "mcp_agent", "git_sync", "forge_push", "outside_delivery")


def enabled(config, name):
    if name == "join":
        from say import join_requests
        return join_requests.enabled()
    if name == "proposals.wlf_text":
        return isinstance(config.get("proposals"), dict) and config["proposals"].get("wlf_text") is True
    block = config.get("features", {})
    if "features" not in config and name in ("reader_reports", "paragraph_comments"):
        block = config  # pre-block scratch configurations
    return name in NAMES and isinstance(block, dict) and block.get(name) is True


def credits(config):
    return enabled(config, "profile_credits") or enabled(config, "paper_release")


def switches(config):
    return {name: enabled(config, name) for name in (*NAMES, "join", "proposals.wlf_text")}


@dataclass(frozen=True)
class Identity:
    id: str
    display_name: str
    roles: dict
    test: bool
    ai: bool

    def role(self, label):
        role = self.roles.get(label, self.roles.get("*"))
        return "author" if role == "maintainer" else role


def identity(user):
    user = user or {}
    roles = user.get("roles")
    if roles is None:
        roles = dict.fromkeys(user.get("roots", []), user.get("role"))
    flags = user.get("flags") or {}
    test = flags.get("test") or user.get("test") or user.get("test_account")
    if hasattr(auth, "test_account"):
        test = test or auth.test_account(user)
    elif (user.get("role") == "reviewer" and user.get("roots") == ["Open science paper"]
          and not user.get("guest") and not user.get("bundle")):
        test = test or user.get("name") in {"Linden Dunmore", "Mira Halloway"}
    ai = (flags.get("ai") or user.get("ai") or user.get("role") in ("ai", "agent")
          or user.get("made_by") in ("ai", "agent"))
    return Identity(user.get("id"), user.get("display_name") or user.get("name"),
                    roles, bool(test), bool(ai))
