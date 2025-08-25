import os
import json
import csv
import re

# --- CONFIGURACIÓN ---
FOLDER_INGLES = 'ingles'
FOLDER_TEXTOS = 'textos'
CSV_OUTPUT_FILE = os.path.join(FOLDER_TEXTOS, 'traducciones.csv')
MAP_OUTPUT_FILE = os.path.join(FOLDER_TEXTOS, 'mapeo.json')
# --------------------

def extract_texts():
    """
    Función principal para extraer los textos a traducir.
    """
    print("Iniciando extracción de textos...")

    if not os.path.exists(FOLDER_TEXTOS):
        os.makedirs(FOLDER_TEXTOS)

    csv_data = []
    map_data = {}
    global_index = 1

    script_pattern = re.compile(r'1 string m_Script = "(.*)"', re.DOTALL)

    for filename in os.listdir(FOLDER_INGLES):
        if filename.endswith('.txt'):
            file_path = os.path.join(FOLDER_INGLES, filename)
            print(f"Procesando archivo: {file_path}")

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                match = script_pattern.search(content)
                if match:
                    raw_json_str = match.group(1)

                    if raw_json_str.startswith('\ufeff'):
                        raw_json_str = raw_json_str[1:]

                    data = None
                    # Intenta parsear directamente (para JSON no escapado)
                    try:
                        data = json.loads(raw_json_str)
                    except json.JSONDecodeError:
                        # Si falla, intenta des-escapar y parsear
                        try:
                            unscaped_str = raw_json_str.replace('\\"', '"').replace('\\r', '\r').replace('\\n', '\n')
                            data = json.loads(unscaped_str)
                        except json.JSONDecodeError as e:
                            print(f"  AVISO: No se pudo parsear el JSON en {file_path} de ninguna manera. Error: {e}")

                    if data:
                        text_entries = data.get('Data', [])
                        for entry in text_entries:
                            entry_id = entry.get('ID')
                            english_text = entry.get('English')

                            if entry_id and english_text is not None:
                                csv_data.append([global_index, english_text, ''])
                                map_data[global_index] = {'file': file_path, 'id': entry_id}
                                global_index += 1
            except Exception as e:
                print(f"Error al leer o procesar el archivo {file_path}: {e}")

    with open(CSV_OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Indice', 'Ingles', 'Español'])
        writer.writerows(csv_data)
    print(f"Archivo CSV creado con éxito en: {CSV_OUTPUT_FILE}")

    with open(MAP_OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(map_data, f, indent=4, ensure_ascii=False)
    print(f"Archivo de mapeo JSON creado con éxito en: {MAP_OUTPUT_FILE}")

    print("\nExtracción completada.")

if __name__ == '__main__':
    extract_texts()
