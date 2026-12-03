import os

def platform_info(request):
    full = os.environ.get(
        "PLATFORM_REQUISITES",
        "Dani Systems (ИП в стадии регистрации)"
    )
    short = os.environ.get("PLATFORM_SHORT_REQUISITES") or full.split(", р/с")[0].strip()
    return {
        "platform_requisites": full,
        "platform_short_requisites": short,
    }
