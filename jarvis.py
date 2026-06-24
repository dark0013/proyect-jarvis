from modules.brain import Brain

brain = Brain()

print("🧠 Jarvis iniciado")
print("Escribe 'salir' para terminar")

while True:

    user = input("\nTú: ")

    if user.lower().strip() == "salir":
        break

    response = brain.process(user)

    print("\nJarvis:")
    print(response)