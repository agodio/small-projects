import os
import argparse
import platform
import shutil
from pathlib import Path

from playwright.sync_api import expect
from playwright.sync_api import sync_playwright

def find_chrome():
    system = platform.system()

    if system == "Darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ]

    elif system == "Windows":
        candidates = [
            str(Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
                / "Google/Chrome/Application/chrome.exe"),
            str(Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
                / "Google/Chrome/Application/chrome.exe"),
            str(Path(os.environ.get("LOCALAPPDATA", ""))
                / "Google/Chrome/Application/chrome.exe"),
        ]

    elif system == "Linux":
        for name in ["google-chrome", "google-chrome-stable",
                     "chromium", "chromium-browser"]:
            path = shutil.which(name)
            if path:
                return path

        candidates = []

    else:
        raise RuntimeError(f"Unsupported OS: {system}")

    for path in candidates:
        if Path(path).is_file():
            return path

    raise RuntimeError("Google Chrome not found")

def leer_archivo_entrada(filename):
    """Lee las líneas: legajo nota archivo."""

    assignments = []

    with open(filename, encoding="utf-8") as f:
        for number, line in enumerate(f, start=1):
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            parts = line.split(maxsplit=1)

            if len(parts) != 2:
                raise ValueError(
                    f"Línea {number} inválida. "
                    "Se esperaba: legajo nota"
                )

            legajo, nota = parts

            assignments.append((legajo, nota))

    return assignments

def procesar_alumno(page, legajo, nota):
    fila = page.locator("tr").filter(
        has=page.locator("td:first-child label").get_by_text(
            str(legajo), exact=True
        )
    )

    if fila.count() == 0:
        print(f"No se encontró el alumno con legajo {legajo}")
        return

    fila.locator('input[name$=":grade"]').fill(str(nota))

def main():
    parser = argparse.ArgumentParser(
        description="Actualiza notas en sga"
    )

    parser.add_argument("archivo", help="Archivo con legajos y notas")

    args = parser.parse_args()

    assignments = leer_archivo_entrada(args.archivo)

    if not assignments:
        raise Exception("El archivo de entrada no contiene alumnos.")

    print(f"Alumnos a procesar: {len(assignments)}")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir="./sga_profile",
            executable_path=find_chrome(),
            headless=False,
            slow_mo=200
        )

        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.set_default_timeout(20000)

            page.goto("https://sga.itba.edu.ar/")

            print(
                "Iniciar sesión y navegar hasta la carga de notas de cursada "
            )

            page.locator('input[type="submit"][name="store"]').wait_for(
                state="visible",
                timeout=60000
            )            

            for legajo, nota in assignments:
                procesar_alumno(page, legajo, nota)

            page.locator('input[type="submit"][name="store"]').click()

        finally:
            context.close()


if __name__ == "__main__":
    main()
