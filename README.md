# AI Recipe Generator

AI Recipe Generator is a smart kitchen assistant that recommends recipes by dish name, ingredients, cuisine, flavour, meal type, servings, and dietary preference. It includes a 10,000-recipe dataset, OpenAI-powered LLM recipe generation, voice input, recipe read-aloud, nutrition estimates, and recipe-specific food images.

## Features

- Search recipes by dish name
- Generate recommendations from available ingredients
- Filter by cuisine, flavour, meal type, and dietary preference
- Vegetarian-only, high-protein, low-calorie, low-carb, and healthy street-food options
- Estimated calories, protein, and carbs per serving
- OpenAI LLM recipe generation
- Voice input and recipe read-aloud
- Recipe-specific images
- Expanded Indian, French, Italian, and dessert recipe dataset

## Tech Stack

- Python
- FastAPI
- HTML, CSS, JavaScript
- scikit-learn
- OpenAI API

## Run Locally

```bash
cd ai-recipe-generator
./venv/bin/uvicorn app.main:app --reload --port 8001

