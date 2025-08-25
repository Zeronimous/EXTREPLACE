import os
import json
import csv
import re

# --- CONFIGURACIÓN ---
FOLDER_ESPANOL = 'espanol'
FOLDER_TEXTOS = 'textos'
CSV_INPUT_FILE = os.path.join(FOLDER_TEXTOS, 'traducciones.csv')
MAP_INPUT_FILE = os.path.join(FOLDER_TEXTOS, 'mapeo.json')
# --------------------

def import_texts():
    """
    Función principal para importar los textos traducidos.
    """
    print("Iniciando importación de textos traducidos...")

    if not all(os.path.exists(f) for f in [CSV_INPUT_FILE, MAP_INPUT_FILE]):
        print(f"Error: No se encontraron '{CSV_INPUT_FILE}' o '{MAP_INPUT_FILE}'.")
        return

    if not os.path.exists(FOLDER_ESPANOL):
        os.makedirs(FOLDER_ESPANOL)

    with open(MAP_INPUT_FILE, 'r', encoding='utf-8') as f:
        map_data = json.load(f)

    translations = {row['Indice']: row['Español'] for row in csv.DictReader(open(CSV_INPUT_FILE, 'r', encoding='utf-8')) if row.get('Español', '').strip()}

    if not translations:
        print("No se encontraron traducciones en el archivo CSV.")
        return

    file_modifications = {}
    for index, spanish_text in translations.items():
        if index in map_data:
            info = map_data[index]
            path = info['file']
            if path not in file_modifications:
                file_modifications[path] = {'path': path, 'translations': {}}
            file_modifications[path]['translations'][info['id']] = spanish_text

    script_line_pattern = re.compile(r'(1 string m_Script = ")(.*)(")', re.DOTALL)

    for file_info in file_modifications.values():
        file_path = file_info['path']

        if not os.path.exists(file_path):
            print(f"Aviso: Archivo original no encontrado, saltando: {file_path}")
            continue

        print(f"Procesando archivo: {file_path}")
        with open(file_path, 'r', encoding='utf-8') as f:
            original_content = f.read()

        match = script_line_pattern.search(original_content)
        if not match:
            print(f"  Aviso: No se encontró la línea 'm_Script' en {file_path}.")
            continue

        prefix, raw_json_str, suffix = match.groups()

        bom = ''
        if raw_json_str.startswith('\ufeff'):
            bom = '\ufeff'
            raw_json_str = raw_json_str[1:]

        # 1. Parsear el JSON, probando ambos formatos.
        data = None
        try: # Probar formato no escapado
            data = json.loads(raw_json_str)
        except json.JSONDecodeError:
            try: # Probar formato escapado
                unscaped_str = raw_json_str.replace('\\"', '"').replace('\\r', '\r').replace('\\n', '\n')
                data = json.loads(unscaped_str)
            except json.JSONDecodeError as e:
                print(f"  AVISO: No se pudo parsear el JSON en {file_path} de ninguna manera. Error: {e}")
                continue # Saltar este archivo si no se puede leer

        # 2. Modificar el objeto Python con las traducciones
        for item in data.get('Data', []):
            if item['ID'] in file_info['translations']:
                item['English'] = file_info['translations'][item['ID']]

        # 3. Reconstruir el string JSON, siempre al formato escapado para consistencia.
        json_entries = []
        for entry in data.get('Data', []):
            json_entries.append(json.dumps(entry, ensure_ascii=False, separators=(',', ':')))

        rebuilt_valid_json = f'{{"Data":[\r\n{",\r\n".join(json_entries)}\r\n]}}'
        final_escaped_str = rebuilt_valid_json.replace('"', '\\"')

        # 4. Reconstruir la línea y el contenido del archivo
        new_script_line = f'{prefix}{bom}{final_escaped_str}{suffix}'
        final_content = script_line_pattern.sub(new_script_line, original_content)

        output_path = os.path.join(FOLDER_ESPANOL, os.path.basename(file_path))
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_content)
        print(f"  Archivo traducido guardado en: {output_path}")

    print("\nImportación completada.")

if __name__ == '__main__':
    import_texts()
