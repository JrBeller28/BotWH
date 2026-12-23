#!/usr/bin/env python3
"""Optional Twilio WhatsApp webhook that dispatches the JasperBot workflow."""

import os
import re
from typing import Any

import requests
from flask import Flask, Response, jsonify, request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

app = Flask(__name__)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "").strip()
GITHUB_REPO = os.getenv("GITHUB_REPO", "").strip()
GITHUB_REF = os.getenv("GITHUB_REF", "main").strip()
GITHUB_WF_FILE = os.getenv("GITHUB_WF_FILE", "jasper_bot.yml").strip()
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
PUBLIC_WEBHOOK_URL = os.getenv("PUBLIC_WEBHOOK_URL", "").strip()
ALLOWED_NUMBERS = {
    item.strip().replace("whatsapp:", "")
    for item in os.getenv("ALLOWED_NUMBERS", "").split(",")
    if item.strip()
}

CELL_INFO = {
    2: "Material Transaction Summary",
    3: "Inventory Move In Progress",
    4: "Monitor SJ In Progress",
    5: "iDempiere ERP",
    6: "Jasper report Cell 6",
    7: "Jasper report Cell 7",
}
ALL_CELLS = sorted(CELL_INFO)

HELP_TEXT = """🤖 *JasperBot — Perintah WhatsApp*

*run*
Jalankan semua cell (2, 3, 4, 5, 6, 7)

*run 2 4*
Jalankan cell tertentu.

*run --deadline 14:30*
Jalankan dengan batas waktu target WIB.

*status*
Cek status eksekusi terakhir.

*help*
Tampilkan bantuan ini."""


def _configuration_error() -> str | None:
    required = {
        "GITHUB_TOKEN": GITHUB_TOKEN,
        "GITHUB_OWNER": GITHUB_OWNER,
        "GITHUB_REPO": GITHUB_REPO,
        "GITHUB_WF_FILE": GITHUB_WF_FILE,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        return "Konfigurasi webhook belum lengkap: " + ", ".join(missing)
    if not ALLOWED_NUMBERS:
        return "ALLOWED_NUMBERS belum diatur; semua nomor akan ditolak."
    return None


def _gh_headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def trigger_workflow(cells: list[int], deadline: str = "") -> dict[str, Any]:
    error = _configuration_error()
    if error:
        return {"ok": False, "status": 0, "error": error}

    url = (
        f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}"
        f"/actions/workflows/{GITHUB_WF_FILE}/dispatches"
    )
    payload: dict[str, Any] = {
        "ref": GITHUB_REF,
        "inputs": {"cell": " ".join(map(str, cells)), "deadline": deadline},
    }
    try:
        response = requests.post(url, headers=_gh_headers(), json=payload, timeout=20)
    except requests.RequestException as exc:
        return {"ok": False, "status": 0, "error": str(exc)}
    return {"ok": response.status_code == 204, "status": response.status_code,
            "error": "" if response.status_code == 204 else response.text[:500]}


def get_latest_run() -> str:
    error = _configuration_error()
    if error:
        return "⚠️ " + error
    url = (
        f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}"
        "/actions/runs?per_page=1"
    )
    try:
        response = requests.get(url, headers=_gh_headers(), timeout=20)
        response.raise_for_status()
        runs = response.json().get("workflow_runs", [])
    except (requests.RequestException, ValueError) as exc:
        return f"⚠️ Gagal mengambil status GitHub Actions: {exc}"
    if not runs:
        return "⚠️ Belum ada run yang tercatat."

    run = runs[0]
    status = run.get("status", "-")
    conclusion = run.get("conclusion") or "-"
    emoji = {
        "completed/success": "✅",
        "completed/failure": "❌",
        "completed/cancelled": "🚫",
        "in_progress/-": "🔄",
        "queued/-": "⏳",
    }.get(f"{status}/{conclusion}", "ℹ️")
    return (
        f"{emoji} *Run #{run.get('run_number', '-') }*\n"
        f"Status: {status}\nKesimpulan: {conclusion}\n"
        f"Mulai: {run.get('created_at', '-')}\n{run.get('html_url', '')}"
    )


def _valid_deadline(value: str) -> bool:
    match = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)", value)
    return bool(match)


def parse_command(message: str) -> str:
    parts = message.strip().split()
    if not parts:
        return HELP_TEXT

    command = parts[0].lower()
    if command in {"help", "bantuan", "menu", "?"}:
        return HELP_TEXT
    if command in {"status", "cek", "check"}:
        return get_latest_run()
    if command != "run":
        return f"❓ Perintah tidak dikenali: `{command}`. Ketik `help`."

    cells: list[int] = []
    deadline = ""
    index = 1
    while index < len(parts):
        token = parts[index]
        if token == "--deadline":
            if index + 1 >= len(parts):
                return "❌ Format deadline: `run --deadline 14:30`."
            deadline = parts[index + 1]
            index += 2
            continue
        if not token.isdigit():
            return f"❌ Parameter tidak dikenali: `{token}`."
        cell = int(token)
        if cell not in CELL_INFO:
            return f"❌ Cell *{cell}* tidak valid. Tersedia: {' '.join(map(str, ALL_CELLS))}."
        cells.append(cell)
        index += 1

    if deadline and not _valid_deadline(deadline):
        return "❌ Format deadline harus HH:MM, contoh `14:30`."
    cells = sorted(set(cells or ALL_CELLS))

    result = trigger_workflow(cells, deadline)
    if not result["ok"]:
        detail = result.get("error") or "Periksa token, izin Actions, nama workflow, dan branch."
        return f"❌ Gagal memicu GitHub Actions (HTTP {result['status']}).\n{detail[:300]}"

    lines = ["✅ *JasperBot berhasil dikirim ke GitHub Actions.*", "", "Cell:"]
    lines.extend(f"• {cell} — {CELL_INFO[cell]}" for cell in cells)
    if deadline:
        lines.append(f"\nDeadline: *{deadline} WIB*")
    lines.append("\nKetik `status` untuk memeriksa progres.")
    return "\n".join(lines)


@app.route("/webhook/whatsapp", methods=["POST"])
def whatsapp_webhook():
    if TWILIO_TOKEN:
        validator = RequestValidator(TWILIO_TOKEN)
        external_url = PUBLIC_WEBHOOK_URL or request.url
        signature = request.headers.get("X-Twilio-Signature", "")
        if not validator.validate(external_url, request.form.to_dict(), signature):
            return Response("Forbidden", status=403)

    sender = request.form.get("From", "").strip().replace("whatsapp:", "")
    body = request.form.get("Body", "").strip()
    response = MessagingResponse()
    message = response.message()

    if not sender or sender not in ALLOWED_NUMBERS:
        message.body("⛔ Nomor tidak diizinkan.")
        return Response(str(response), mimetype="text/xml")

    print(f"[WA] {sender}: {body!r}")
    message.body(parse_command(body))
    return Response(str(response), mimetype="text/xml")


@app.route("/health", methods=["GET"])
def health():
    error = _configuration_error()
    return jsonify({"status": "ok" if not error else "needs_configuration",
                    "workflow": GITHUB_WF_FILE,
                    "configuration_error": error}), (200 if not error else 503)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
