from flask import Flask, request, jsonify
from flask_cors import CORS
from pydantic import BaseModel
from typing import List
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


class MovieData(BaseModel):
    title: str
    year: int
    rating: float
    genre: List[str]   # values from: drama, accion, comedia, thriller, horror, historica, musical
    tags: List[str]    # 3 short tags in Spanish
    desc: str          # max 130 chars, in Spanish
    color: List[str]   # exactly 2 dark hex colors matching movie vibe
    emoji: str         # 1 relevant emoji
    found: bool        # False if movie not found or not Black cinema


SYSTEM = """Eres una base de datos de cine especializada en películas con elenco o directores afronegros.

Dado el título de una película, devuelve sus datos en el JSON solicitado.

Reglas:
- `genre`: usa solo valores del conjunto: drama, accion, comedia, thriller, horror, historica, musical. Puedes incluir varios.
- `tags`: 3 etiquetas cortas en español (ej: "Drama", "Biopic", "Cannes")
- `desc`: descripción atractiva en español, máximo 130 caracteres
- `color`: dos colores hex oscuros que evoquen la estética de la película (ej: ["#1a0a00", "#5c2000"])
- `emoji`: un emoji representativo de la película
- `found`: true si la película tiene elenco o director afronegro prominente, false si no la conoces o no cumple el criterio
- Si `found` es false, rellena el resto con datos inventados mínimos"""

@app.route("/api/search", methods=["GET"])
def search_movie():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "No query provided"}), 400

    try:
        response = client.messages.parse(
            model="claude-opus-4-6",
            max_tokens=512,
            system=SYSTEM,
            messages=[
                {"role": "user", "content": f"Película: {query}"}
            ],
            output_format=MovieData,
        )
        data = response.parsed_output.model_dump()
        return jsonify(data)

    except anthropic.AuthenticationError:
        return jsonify({"error": "API key inválida"}), 401
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("BlackCinema AI Server corriendo en http://localhost:5050")
    app.run(port=5050, debug=False)
