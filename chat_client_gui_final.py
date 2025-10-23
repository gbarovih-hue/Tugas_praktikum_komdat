#!/usr/bin/env python3
"""
chat_client_gui_final.py
Versi final: menampilkan semua pesan (dari pengirim dan client lain), layout fleksibel, dan thread-safe.
"""

import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 65432

class ChatClient:
    def __init__(self, master):
        self.master = master
        master.title("TCP Chat Client")
        master.geometry("600x450")
        master.minsize(400, 300)
        master.configure(bg="#e9f1f6")

        self.sock = None
        self.connected = False
        self.nickname = ""

        # ===== FRAME LOGIN =====
        self.frame_login = tk.Frame(master, bg="#e9f1f6")
        tk.Label(self.frame_login, text="Masukkan Nickname", font=("Arial", 12), bg="#e9f1f6").pack(pady=10)
        self.entry_nick = tk.Entry(self.frame_login, font=("Arial", 12), width=30)
        self.entry_nick.pack(pady=5)
        self.btn_connect = tk.Button(self.frame_login, text="Connect", command=self.connect_to_server, font=("Arial", 11))
        self.btn_connect.pack(pady=10)
        self.frame_login.pack(expand=True)

        # ===== FRAME CHAT =====
        self.frame_chat = tk.Frame(master, bg="#e9f1f6")
        self.frame_chat.rowconfigure(0, weight=1)
        self.frame_chat.columnconfigure(0, weight=1)

        self.text_area = scrolledtext.ScrolledText(
            self.frame_chat, wrap=tk.WORD, font=("Consolas", 10),
            state=tk.DISABLED, bg="white"
        )
        self.text_area.grid(row=0, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")

        self.entry_message = tk.Entry(self.frame_chat, font=("Arial", 11))
        self.entry_message.grid(row=1, column=0, padx=(10, 5), pady=(0, 10), sticky="ew")
        self.entry_message.bind("<Return>", self.send_message)

        self.btn_send = tk.Button(self.frame_chat, text="Kirim", command=self.send_message, font=("Arial", 10))
        self.btn_send.grid(row=1, column=1, padx=(0, 10), pady=(0, 10), sticky="ew")

        self.btn_quit = tk.Button(self.frame_chat, text="Keluar", command=self.disconnect, font=("Arial", 10))
        self.btn_quit.grid(row=1, column=2, padx=(0, 10), pady=(0, 10), sticky="ew")

        self.frame_chat.columnconfigure(0, weight=3)
        self.frame_chat.columnconfigure(1, weight=1)
        self.frame_chat.columnconfigure(2, weight=1)

    # ===== Koneksi ke server =====
    def connect_to_server(self):
        nick = self.entry_nick.get().strip()
        if not nick:
            messagebox.showwarning("Peringatan", "Nickname tidak boleh kosong!")
            return
        self.nickname = nick

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((SERVER_HOST, SERVER_PORT))
            self.connected = True
        except Exception as e:
            messagebox.showerror("Koneksi Gagal", f"Tidak dapat terhubung ke server:\n{e}")
            return

        # Terima pesan awal
        try:
            welcome = self.sock.recv(4096).decode(errors="replace")
            if welcome:
                self.display_message(welcome.strip())
        except:
            pass

        # Kirim nickname
        try:
            self.sock.sendall((nick + "\n").encode("utf-8"))
        except Exception as e:
            self.display_message(f"[Error] Tidak bisa mengirim nickname: {e}")

        # Jalankan thread untuk menerima pesan
        threading.Thread(target=self.receive_messages, daemon=True).start()

        # Ubah tampilan
        self.frame_login.pack_forget()
        self.frame_chat.pack(fill=tk.BOTH, expand=True)
        self.master.title(f"TCP Chat - {nick}")

    # ===== Terima pesan dari server =====
    def receive_messages(self):
        buffer = ""
        while self.connected:
            try:
                data = self.sock.recv(4096)
                if not data:
                    self.master.after(0, lambda: self.display_message("[Terputus dari server]"))
                    break
                buffer += data.decode("utf-8", errors="replace")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    # gunakan default argumen agar lambda tidak kehilangan value line
                    self.master.after(0, lambda msg=line.strip(): self.display_message(msg))
            except Exception as e:
                self.master.after(0, lambda: self.display_message(f"[Error koneksi: {e}]"))
                break
        self.connected = False

    # ===== Tampilkan pesan ke area chat =====
    def display_message(self, message):
        if not message.strip():
            return
        self.text_area.config(state=tk.NORMAL)
        self.text_area.insert(tk.END, message + "\n")
        self.text_area.see(tk.END)
        self.text_area.config(state=tk.DISABLED)

    # ===== Kirim pesan =====
    def send_message(self, event=None):
        msg = self.entry_message.get().strip()
        if not msg:
            return
        try:
            self.sock.sendall((msg + "\n").encode("utf-8"))
            # tampilkan juga pesan sendiri agar sinkron seperti di versi terminal
            self.display_message(f"{self.nickname}: {msg}")
            self.entry_message.delete(0, tk.END)
            if msg.lower() == "/quit":
                self.disconnect()
        except Exception as e:
            self.display_message(f"[Gagal mengirim pesan: {e}]")

    # ===== Putuskan koneksi =====
    def disconnect(self):
        if self.connected and self.sock:
            try:
                self.sock.sendall("/quit\n".encode("utf-8"))
                self.sock.close()
            except:
                pass
        self.connected = False
        self.master.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClient(root)
    root.mainloop()
