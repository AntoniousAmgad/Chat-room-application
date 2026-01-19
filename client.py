import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

class ChatClientGUI:
    def __init__(self, host="127.0.0.1", port=5000, username="Guest"):
        self.host = host
        self.port = port
        self.username = username
        self.sock = None
        self.running = True

        # ---------------- GUI SETUP ----------------
        self.root = tk.Tk()
        self.root.title(f"Chat Client - {self.username}")
        self.root.geometry("500x400")

        self.chat_area = scrolledtext.ScrolledText(self.root, state="disabled", wrap=tk.WORD)
        self.chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        self.entry_frame = tk.Frame(self.root)
        self.entry_frame.pack(fill=tk.X, padx=10, pady=5)

        self.msg_entry = tk.Entry(self.entry_frame)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.msg_entry.bind("<Return>", self.send_message)

        self.send_btn = tk.Button(self.entry_frame, text="Send", command=self.send_message)
        self.send_btn.pack(side=tk.RIGHT)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- NETWORKING ----------------
    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            self.sock.sendall((self.username + "\n").encode("utf-8"))
            self.append_message(f"Connected to {self.host}:{self.port} as {self.username}")
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            self.root.destroy()
            return

        recv_thread = threading.Thread(target=self.receive_loop, daemon=True)
        recv_thread.start()

    def receive_loop(self):
        try:
            sock_file = self.sock.makefile("r")
            for line in sock_file:
                if not line:
                    break
                self.append_message(line.rstrip())
        except Exception as e:
            self.append_message(f"[Receive error] {e}")
        finally:
            self.running = False

    def send_message(self, event=None):
        msg = self.msg_entry.get().strip()
        if not msg or not self.running:
            return

        try:
            self.sock.sendall((msg + "\n").encode("utf-8"))
        except Exception as e:
            self.append_message(f"[Send error] {e}")

        if msg == "/quit":
            self.on_close()
            return

        self.msg_entry.delete(0, tk.END)

    # ---------------- UI HELPERS ----------------
    def append_message(self, message):
        self.chat_area.configure(state="normal")
        self.chat_area.insert(tk.END, message + "\n")
        self.chat_area.yview(tk.END)
        self.chat_area.configure(state="disabled")

    def on_close(self):
        self.running = False
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.connect()
        self.root.mainloop()


# ---------------- ENTRY POINT ----------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print(f"Usage: python {sys.argv[0]} <host> <port> [username]")
        sys.exit(1)

    host = sys.argv[1]
    port = int(sys.argv[2])
    username = sys.argv[3] if len(sys.argv) >= 4 else "Guest"

    app = ChatClientGUI(host, port, username)
    app.run()
