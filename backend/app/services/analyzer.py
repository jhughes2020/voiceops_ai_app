from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Tuple

from .llm_client import call_llm_for_analysis


# --- Heuristic patterns for common CUBE / dial plan issues ---
PATTERNS: List[Tuple[re.Pattern, Dict[str, Any]]] = [
    (
        re.compile(r"Incorrect format for E\.164 Number", re.IGNORECASE),
        {
            "summary": "CUBE rejected the destination-pattern because it is not in the expected E.164 destination-pattern format.",
            "why": (
                "In Cisco IOS voice dial-peers, 'destination-pattern' uses Cisco dial plan syntax, not full regex."
                " Certain characters (like a leading '+') are not accepted unless escaped/encoded per Cisco pattern rules."
            ),
            "causes": [
                "Using '+' directly in destination-pattern (treated as invalid character)",
                "Using regex-style syntax instead of IOS dial plan syntax",
                "Mixing E.164 representation with IOS destination-pattern rules",
            ],
            "fixes": [
                "If matching E.164 with '+', use voice translation rules to add '+' (E.164) AFTER matching 10/11 digits.",
                "Use destination-pattern with digits and wildcards only (e.g., '..........' for 10 digits).",
                "Validate dial-peer configuration with 'show dialplan number' and test calls after applying translation-profile.",
            ],
            "commands": [
                "show dialplan number <called-number>",
                "show run | section dial-peer",
                "show voice translation-rule <tag>",
                "show voice translation-profile <tag>",
            ],
            "confidence": "high",
        },
    ),
    (
        re.compile(r"MORE_DIGITS_NEEDED", re.IGNORECASE),
        {
            "summary": "No dial-peer matched the current digits; IOS expects more digits or a terminating key.",
            "why": (
                "The dial plan match engine didn't find a complete match. This often happens when patterns are too specific,"
                " when the called number format differs from expected (10D vs 11D vs E.164), or when you need a .T pattern"
                " or an explicit destination-pattern for the called number."
            ),
            "causes": [
                "Called number format mismatch (e.g., CUCM sends 10 digits but dial-peer expects 11 or E.164)",
                "Missing or incorrect destination-pattern on the intended outbound dial-peer",
                "Presence of prefix/translation causing number to not match patterns",
            ],
            "fixes": [
                "Use 'show dialplan number <digits>' to confirm which dial-peers match (inbound and outbound).",
                "Ensure outbound dial-peer has a destination-pattern that matches what CUCM sends (e.g., '..........' for 10 digits).",
                "Apply translation-profile to normalize numbers (10D->E.164, add country code, remove access codes).",
            ],
            "commands": [
                "show dialplan number <called-number>",
                "show dial-peer voice summary",
                "debug voice dialpeer",
                "debug ccsip messages",
            ],
            "confidence": "high",
        },
    ),
    (
        re.compile(r"SESS-SVR-GRP|server-group|session server-group", re.IGNORECASE),
        {
            "summary": "Dial-peer is configured to use a session server-group; if no servers are UP, calls will fail.",
            "why": (
                "When a dial-peer uses 'session server-group', IOS selects an available target from that group."
                " If the group is missing, misconfigured, or all entries are down/unreachable, the dial-peer cannot route calls."
            ),
            "causes": [
                "Server-group not defined or wrong tag referenced on dial-peer",
                "SIP OPTIONS keepalive not configured or failing",
                "Network reachability/DNS/SRV issues to the ITSP SBC",
            ],
            "fixes": [
                "Confirm voice class server-group exists and has correct IP/FQDN targets.",
                "Enable SIP OPTIONS ping/keepalive to monitor target health.",
                "If you only have one ITSP SBC, you can use 'session target ipv4:<ip>' instead of a server-group.",
            ],
            "commands": [
                "show voice class server-group <tag>",
                "show sip-ua register status",
                "show sip-ua connections udp detail",
                "show ip route <itsp-ip>",
            ],
            "confidence": "medium",
        },
    ),
    (
        re.compile(r"SIP/2\.0\s+4\d\d|SIP/2\.0\s+5\d\d", re.IGNORECASE),
        {
            "summary": "The SIP call was rejected with a 4xx/5xx response; the code indicates where to focus.",
            "why": (
                "4xx errors are often request/number/auth/policy issues; 5xx errors are often upstream server/SBC or routing failures."
                " CUBE troubleshooting usually requires reading the SIP messages around the response and checking dial-peer selection and translations."
            ),
            "causes": [
                "Wrong called/calling number format for the ITSP",
                "Authentication/registration issues (if required)",
                "ITSP/SBC policy blocks or outage",
                "Codec, SDP, or SIP header mismatches",
            ],
            "fixes": [
                "Identify the exact response code (e.g., 404, 480, 486, 503) and inspect SIP headers and Request-URI.",
                "Validate outbound dial-peer match and applied translation-profiles.",
                "Check codec class, dtmf-relay, and SIP profiles if headers must be rewritten.",
            ],
            "commands": [
                "debug ccsip messages",
                "debug voice ccapi inout",
                "show call active voice brief",
            ],
            "confidence": "medium",
        },
    ),
]


def heuristic_analyze(log_text: str) -> Dict[str, Any]:
    for pattern, payload in PATTERNS:
        if pattern.search(log_text):
            return {
                "summary": payload["summary"],
                "why_this_happens": payload["why"],
                "likely_causes": payload["causes"],
                "recommended_fixes": payload["fixes"],
                "suggested_commands": payload["commands"],
                "confidence": payload["confidence"],
                "used_llm": False,
            }

    return {
        "summary": "Log pattern not recognized by heuristics; providing a safe, general troubleshooting playbook.",
        "why_this_happens": (
            "Cisco CUBE issues usually come down to dial-peer matching, number normalization (translations), SIP signaling,"
            " or reachability to the next-hop (CUCM/Webex/ITSP). Without a known signature, the safest next step is to confirm"
            " dial-peer selection and inspect SIP messages around the failure."
        ),
        "likely_causes": [
            "Dial-peer mismatch due to number format differences (10D/11D/E.164)",
            "Translation rules or preferences altering the called/calling number unexpectedly",
            "SIP transport/reachability issues (routing, firewall, NAT)",
            "Codec/SDP mismatch or SIP header requirements from ITSP",
        ],
        "recommended_fixes": [
            "Run 'show dialplan number <called-number>' and verify expected dial-peer matches.",
            "Confirm translation-profiles on inbound/outbound dial-peers and test normalized output.",
            "Capture 'debug ccsip messages' and 'debug voice ccapi inout' during a test call and review response codes.",
            "Validate network path to CUCM/Webex/ITSP SBC (ACLs, NAT, routes).",
        ],
        "suggested_commands": [
            "show dialplan number <called-number>",
            "show dial-peer voice summary",
            "show run | section voice translation",
            "debug ccsip messages",
            "debug voice ccapi inout",
        ],
        "confidence": "low",
        "used_llm": False,
    }


def analyze_cube_log(log_text: str, context: str | None = None) -> Dict[str, Any]:
    """Main entry point.

    If OPENAI_API_KEY is set, use the LLM for a higher-quality plain-English analysis.
    Otherwise, fall back to deterministic heuristics.
    """

    use_llm = bool(os.getenv("OPENAI_API_KEY"))

    if use_llm:
        try:
            llm_result = call_llm_for_analysis(log_text=log_text, context=context)
            llm_result["used_llm"] = True
            return llm_result
        except Exception:
            # Never hard-fail; fall back to heuristics.
            return heuristic_analyze(log_text)

    return heuristic_analyze(log_text)
