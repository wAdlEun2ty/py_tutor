import subprocess
import sys
import os
import toml
import re

# Konfigurasi default
DEFAULT_CONFIG = {
    'model': 'deepseek-coder-v2',
    'style': 'conventional',
    'prompt': '',
    'auto_commit': False,
    'auto_push': False
}

def run_cmd(cmd):
    """Jalankan command shell dan kembalikan output."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout.strip()

def read_diff_file(diff_file):
    """Baca isi file diff."""
    try:
        with open(diff_file, 'r') as file:
            return file.read()
    except FileNotFoundError:
        print(f"[!] File diff tidak ditemukan: {diff_file}")
        sys.exit(1)

def generate_commit_message(diff_text, config):
    """Gunakan Ollama untuk membuat commit message dari diff."""
    # Template prompt profesional dengan konvensional commit
    prompt = f"""
Buatkan commit message profesional dari git diff berikut dengan ketentuan:
1. Format: <emoji> <type>(<scope>): <deskripsi singkat>
2. Type: fix|feat|docs|style|refactor|perf|test|chore
3. Gunakan imperative mood (contoh: "tambahkan" bukan "menambahkan")
4. Maksimal 50 karakter untuk deskripsi
5. Bahasa Inggris profesional
6. Sertakan detail penting di body message

{config.get('prompt', '')}

Contoh:
🐛 fix(auth): perbaikan validasi email
✨ feat(api): tambahkan endpoint /v2/users
📝 docs(readme): perbarui instruksi instalasi

Diff:

{diff_text}

"""
    model_name = config.get('model', DEFAULT_CONFIG['model'])
    result = subprocess.run(
        ["ollama", "run", model_name, prompt],
        capture_output=True,
        text=True
    )
    return result.stdout.strip()

def clean_commit_message(raw_msg):
    """Bersihkan output dari Ollama untuk dapatkan commit message."""
    # Ambil hanya bagian pertama sebelum prompt berikutnya
    if "```" in raw_msg:
        parts = raw_msg.split("```")
        if len(parts) > 1:
            return parts[1].strip()
    
    # Hapus baris yang tidak perlu
    lines = raw_msg.split('\n')
    cleaned = []
    for line in lines:
        if not line.startswith('>>>') and not line.startswith('```'):
            cleaned.append(line)
    
    return '\n'.join(cleaned).strip()

def commit_and_push(commit_msg, config):
    """Lakukan commit dan push dengan pesan yang diberikan."""
    # Commit perubahan
    print("\n⏳ Melakukan commit...")
    commit_cmd = ["git", "commit", "-m", commit_msg]
    commit_result = run_cmd(commit_cmd)
    print(commit_result)
    
    # Push otomatis jika diaktifkan
    if config.get('auto_push', False):
        print("\n⏳ Pushing to remote...")
        push_result = run_cmd(["git", "push"])
        print(push_result)
    else:
        print("\nℹ️ Commit berhasil tanpa push (aktifkan auto_push di konfigurasi)")

def load_config(config_file):
    """Muat konfigurasi dari file TOML."""
    try:
        with open(config_file, 'r') as file:
            config = toml.load(file)
            return {**DEFAULT_CONFIG, **config}
    except FileNotFoundError:
        print(f"[!] File konfigurasi {config_file} tidak ditemukan, menggunakan default.")
        return DEFAULT_CONFIG
    except Exception as e:
        print(f"[!] Error membaca konfigurasi: {e}")
        return DEFAULT_CONFIG

def main():
    # Setup argument parser
    import argparse
    parser = argparse.ArgumentParser(description='AI Commit Message Generator')
    parser.add_argument('--p', dest='config_file', required=True, help='File konfigurasi TOML')
    parser.add_argument('--diff', dest='diff_file', default='example.diff', help='File diff (default: example.diff)')
    args = parser.parse_args()

    # Pastikan di repo git
    if not os.path.exists(".git"):
        print("[!] Script ini harus dijalankan di folder Git repo.")
        sys.exit(1)

    # Muat konfigurasi
    config = load_config(args.config_file)
    
    # Baca file diff
    diff_text = read_diff_file(args.diff_file)
    if not diff_text:
        print("[!] Diff kosong, tidak ada yang di-generate.")
        sys.exit(1)

    # Generate commit message
    print("\n🧠 Membuat commit message profesional...")
    raw_msg = generate_commit_message(diff_text, config)
    commit_msg = clean_commit_message(raw_msg)
    
    # Tampilkan hasil
    print("\n💡 Rekomendasi Commit Message:")
    print("--------------------------------")
    print(commit_msg)
    print("--------------------------------")
    
    # Konfirmasi commit
    if config.get('auto_commit', False):
        print("\n🚀 Auto-commit diaktifkan...")
        commit_and_push(commit_msg, config)
    else:
        choice = input("\n✅ Commit dengan pesan ini? [y/n]: ").lower()
        if choice == 'y':
            commit_and_push(commit_msg, config)
        else:
            print("Operasi dibatalkan")
            print(f"Kalau mau commit manual: git commit -m \"{commit_msg[:50]}...\"")

if __name__ == "__main__":
    main()