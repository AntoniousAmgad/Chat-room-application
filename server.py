import socket
import threading
import queue
from streamlit import text


class ChatServer:
    def __init__(self, host='0.0.0.0', port=5000):
       # Server network configuration
       self.host = host
       self.port = port

       # Will hold the main listening socket
       self.server_socket = None

       # Mapping of client_socket -> username
       self.clients = {}
       # Lock to protect shared structures like self.clients and log file writes
       self.lock = threading.Lock()

       # Log file to store entire chat history
       self.log_file = "chat.log"

       self.msg_queue = queue.Queue()

    # ------------------------------------------------------
    # Logging functions
    # ------------------------------------------------------
    def append_to_log(self, message: str):
        """Append a message to the chat log file."""
        with self.lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(message)
    

    def load_log(self) -> str:
        """Return the entire chat log contents (or empty if none)."""
        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return ""

    # ------------------------------------------------------
    # Server Setup
    # ------------------------------------------------------
    def start(self):
        # Create a TCP socket using IPv4 (AF_INET) and STREAM mode (TCP)
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

         # Bind socket to the host and port
        self.server_socket.bind((self.host, self.port))

        # Listen for incoming connections and holds up to 10 connections in the queue 
        self.server_socket.listen(10)

        print(f"Chat server started on {self.host}:{self.port}")

        # Start accepting connections in a loop
        try:
            self.accept_loop()
        except KeyboardInterrupt:
            print("\n[!] Server shutting down...")
        finally:
            self.shutdown()

    # ------------------------------------------------------
    # Accept loop
    # ------------------------------------------------------
    def accept_loop(self):
        """Main loop: wait for clients and spawn a thread for each one."""
        while True:
            client_socket, addr = self.server_socket.accept()
            print(f"New connection from {addr}")

            # Create a thread to handle this new client
            t = threading.Thread(target=self.handle_client, args=(client_socket, addr))
            t.start()

    # ------------------------------------------------------
    # Client handler
    # ------------------------------------------------------
    def handle_client(self, client_socket, addr):
        """Handle username exchange, message receiving, and disconnection."""
        try:
            # First message from client = username
            # user_name = client_socket.recv(1024).decode().strip()
            client_file = client_socket.makefile("r")
            user_name = client_file.readline().strip()

            if not user_name:
                client_socket.close()
                return
            
            # Add client to the connected clients dictionary
            with self.lock:
                self.clients[client_socket] = user_name

                # Send entire chat history to the new client
                history = self.load_log()
                if history:
                    client_socket.sendall(history.encode("utf-8"))

            # Announce that the user joined and log it
            self.append_to_log(f"***{user_name} has joined the chat.***\n")
            self.broadcast(f"***{user_name} has joined the chat.***\n")
            
            print(f"[i] {user_name} joined from {addr}")
            
            # Main message receiving loop
            while True:
                msg = client_file.readline()
                # Empty = disconnected
                if not msg:
                    break  # client disconnected
                
                # Special command to quit
                if msg == "/quit":
                    break

                msg = msg.strip()
                
                # Format the chat message
                formatted = f"[{user_name}]: {msg}\n"

                # Save to chat log 
                self.append_to_log(formatted)

                # Broadcast to all other clients
                self.broadcast(formatted, exclude_socket=client_socket)

                print(f"[msg] {formatted.strip()}")

        except Exception as e:
            print(f"Error receiving username from {addr}: {e}")
            client_socket.close()
            return
        
        finally:
            # Clean up on disconnect
            with self.lock:
                username = self.clients.pop(client_socket, "Unknown")

            # Log and broadcast user leaving
            leave_msg = f"*** {username} has left the chat ***\n"
            self.append_to_log(leave_msg)
            self.broadcast(leave_msg)

            print(f"[i] {username} disconnected")
            
            client_socket.close()

    # ------------------------------------------------------
    # Broadcast
    # ------------------------------------------------------
    def broadcast(self, message, exclude_socket=None):
    # Sends a message to all connected clients.
    # If exclude_socket is provided, send '[Me]' formatting to that socket.

    # Extract the part after ":" so sender gets a "Me" prefix
        pos = message.find(":")

        if pos != -1:
            # Build "[Me]: message" to show differently to the sender
            temp = "[Me]: " + message[pos + 1:]

        with self.lock:
            for sock, user in list(self.clients.items()):

                # Sender should receive the "[Me]" version
                if sock is exclude_socket:
                    try:
                        sock.sendall(temp.encode("utf-8"))
                    except:
                        pass

                # Everyone else gets the normal version
                else:
                    try:
                        sock.sendall(message.encode("utf-8"))
                    except:
                        pass
    
    # ------------------------------------------------------
    # Shutdown
    # ------------------------------------------------------
    def shutdown(self):
    # Close all client connections and the server socket.
        with self.lock:
            for sock in self.clients.keys():
                try:
                    sock.close()
                except Exception:
                    pass
            self.clients.clear()
    # Close main server socket
        if self.server_socket:
            self.server_socket.close()
            self.server_socket = None

if __name__ == "__main__":
    # Start server on default or custom port
    server = ChatServer(host="0.0.0.0", port=5000)
    server.start()

    
