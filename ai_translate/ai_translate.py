from dotenv import load_dotenv
import os
from openai import OpenAI

load_dotenv()
# Initialize client (make sure you set your OPENAI_API_KEY in .env)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def translate_text(text: str, target_language: str) -> str:
    """
    Translate a given string into the target language using OpenAI.

    Args:
        text (str): input text to translate
        target_language (str): language you want to translate into

    Returns:
        str: translated text
    """

    prompt = f"Translate the following text into {target_language}:\n\n{text}"

    response = client.chat.completions.create(
        model="gpt-5-mini",
        messages=[
            {
                "role": "system",
                "content": f"You are a {target_language} translation assistant. Respond with the best translation for the prompt, and nothing else. Using context not translate items contained in `{{}}` but put them in the correct syntax position",
            },
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content.strip()


def main():
    while True:
        text_to_translate = input(
            "\nenter text to translate ('quit' to exit) > "
        ).strip()

        if text_to_translate.lower() == "quit":
            break

        if not text_to_translate:
            print("text cannot be blank")
            continue

        target_language = input("enter target language > ").strip()

        if not target_language:
            print("language cannot be blank")
            continue

        result = translate_text(text_to_translate, target_language)
        print(f"Translation: {result}")


if __name__ == "__main__":
    main()
