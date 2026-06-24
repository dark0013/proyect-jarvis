from modules.brain import Brain

brain = Brain()

print("🧠 Jarvis iniciado")
print("Escribe salir para terminar")

while True:

    user = input("\nTú: ")

    if user.lower() == "salir":
        break

    response = brain.ask(user)

    print("\nJarvis:")
    print(response)