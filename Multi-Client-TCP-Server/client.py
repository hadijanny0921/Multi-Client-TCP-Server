import socket
import threading

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 9469

client_running = True


def receive_messages(client_socket):
    global client_running

    try:
        client_file = client_socket.makefile("r")

        while client_running:
            message = client_file.readline()

            if message == "":
                break

            print(message.strip())

    except (ConnectionResetError, OSError):
        pass

    client_running = False


def main():
    global client_running

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client_socket.connect((SERVER_HOST, SERVER_PORT))

        print("Connected to server.")
        print("Enter commands below:")

        # Allows messages from other clients to appear at any time
        receive_thread = threading.Thread(
            target=receive_messages,
            args=(client_socket,)
        )

        receive_thread.daemon = True
        receive_thread.start()

        while client_running:
            command = input()

            if command.strip() == "":
                continue

            try:
                client_socket.sendall((command + "\n").encode())
            except (BrokenPipeError, OSError):
                break

            command_name = command.split()[0].upper()

            if command_name == "LOGOUT":
                receive_thread.join(timeout=2)
                break

            # A rejected shutdown must not close the client.
            # On successful shutdown the receiver observes EOF.

    except (EOFError, KeyboardInterrupt):
        pass

    except ConnectionRefusedError:
        print("Could not connect to the server.")

    except OSError as error:
        print(f"Client error: {error}")

    finally:
        client_running = False

        try:
            client_socket.close()
        except OSError:
            pass

        print("Client closed.")


if __name__ == "__main__":
    main()

