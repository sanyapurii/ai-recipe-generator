console.log("RECIPE JS LOADED 8001");
let ingredientsList = [];
let currentRecipe = null;
let recognition = null;

window.onload = function () {
    const savedTheme = localStorage.getItem("theme") || "dark";
    document.body.classList.add(savedTheme);
    updateThemeButton(savedTheme);
};

function updateThemeButton(theme) {
    const btn = document.getElementById("themeToggle");
    if (btn) {
        btn.innerText = theme === "dark" ? "☀️" : "🌙";
    }
}

function toggleTheme() {
    if (document.body.classList.contains("dark")) {
        document.body.classList.remove("dark");
        document.body.classList.add("light");
        localStorage.setItem("theme", "light");
        updateThemeButton("light");
    } else {
        document.body.classList.remove("light");
        document.body.classList.add("dark");
        localStorage.setItem("theme", "dark");
        updateThemeButton("dark");
    }
}

function handleIngredientKey(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        addIngredient();
    }
}

function addIngredient() {
    const input = document.getElementById("ingredientInput");
    const value = input.value.trim();

    if (!value) return;

    const splitValues = value
        .split(",")
        .map(v => v.trim())
        .filter(v => v !== "");

    splitValues.forEach(item => {
        const lower = item.toLowerCase();
        if (!ingredientsList.includes(lower)) {
            ingredientsList.push(lower);
        }
    });

    renderIngredients();
    input.value = "";
}

function removeIngredient(index) {
    ingredientsList.splice(index, 1);
    renderIngredients();
}

function renderIngredients() {
    const ingredientList = document.getElementById("ingredientList");
    ingredientList.innerHTML = ingredientsList
        .map((item, index) => `
            <span class="tag">
                ${item}
                <span class="remove-btn" onclick="removeIngredient(${index})">✕</span>
            </span>
        `)
        .join("");
}

function selectSingleCard(el, groupId) {
    document.querySelectorAll(`#${groupId} .goal-card`).forEach(card => {
        card.classList.remove("active");
    });
    el.classList.add("active");
}

function selectSingleChip(el, groupId) {
    document.querySelectorAll(`#${groupId} .chip`).forEach(chip => {
        chip.classList.remove("active");
    });
    el.classList.add("active");
}

function getSelectedCardValue(groupId) {
    const active = document.querySelector(`#${groupId} .goal-card.active`);
    return active ? active.dataset.value : "";
}

function getSelectedChipValue(groupId) {
    const active = document.querySelector(`#${groupId} .chip.active`);
    return active ? active.dataset.value : "";
}

function updateServings(val) {
    document.getElementById("servingValue").innerText = val;
}

function setVoiceStatus(message) {
    const status = document.getElementById("voiceStatus");
    if (status) {
        status.innerText = message;
    }
}

function getSpeechRecognition() {
    return window.SpeechRecognition || window.webkitSpeechRecognition;
}

function startVoiceAssistant() {
    const SpeechRecognition = getSpeechRecognition();

    if (!SpeechRecognition) {
        setVoiceStatus("Voice input is not supported in this browser. Please try Chrome or Edge.");
        return;
    }

    if (recognition) {
        recognition.stop();
    }

    recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = function () {
        setVoiceStatus("Listening from the dish-name field... say a dish name, or say ingredients followed by your ingredients.");
        document.getElementById("voiceButton").classList.add("listening");
    };

    recognition.onerror = function (event) {
        setVoiceStatus(`Voice input error: ${event.error}`);
        document.getElementById("voiceButton").classList.remove("listening");
    };

    recognition.onend = function () {
        document.getElementById("voiceButton").classList.remove("listening");
    };

    recognition.onresult = function (event) {
        const transcript = event.results[0][0].transcript.trim();
        handleVoiceCommand(transcript);
    };

    recognition.start();
}

function handleVoiceCommand(transcript) {
    const cleanedTranscript = transcript
        .replace(/[.?!]/g, "")
        .replace(/\s+/g, " ")
        .trim();
    const lower = cleanedTranscript.toLowerCase();

    setVoiceStatus(`Heard: "${cleanedTranscript}"`);

    if (lower.startsWith("ingredients ") || lower.startsWith("ingredient ")) {
        const spokenIngredients = cleanedTranscript.replace(/^ingredients?\s+/i, "");
        addIngredientsFromText(spokenIngredients);
        document.getElementById("dishNameInput").value = "";
        setVoiceStatus(`Added ingredients from voice: ${spokenIngredients}`);
        return;
    }

    const dishName = cleanedTranscript
        .replace(/^(search for|find|make|recipe for|show me|cook)\s+/i, "")
        .trim();

    document.getElementById("dishNameInput").value = dishName;
    setVoiceStatus(`Searching for recipe: ${dishName}`);
    generate();
}

function addIngredientsFromText(value) {
    const splitValues = value
        .split(/,| and /)
        .map(v => v.trim().toLowerCase())
        .filter(v => v !== "");

    splitValues.forEach(item => {
        if (!ingredientsList.includes(item)) {
            ingredientsList.push(item);
        }
    });

    renderIngredients();
}

function buildRecipeSpeech(recipe) {
    if (!recipe) return "";

    const ingredients = recipe.ingredients
        .map((ingredient, index) => `Ingredient ${index + 1}: ${ingredient}.`)
        .join(" ");
    const instructions = recipe.instructions
        .map((step, index) => `Step ${index + 1}: ${step}.`)
        .join(" ");

    return `${recipe.name}. Cuisine: ${recipe.cuisine}. Meal: ${recipe.meal}. Ingredients. ${ingredients} Instructions. ${instructions}`;
}

function readCurrentRecipe() {
    if (!currentRecipe) {
        setVoiceStatus("Generate or open a recipe first, then I can read it aloud.");
        return;
    }

    if (!("speechSynthesis" in window)) {
        setVoiceStatus("Voice reading is not supported in this browser.");
        return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(buildRecipeSpeech(currentRecipe));
    utterance.lang = "en-IN";
    utterance.rate = 0.92;
    utterance.pitch = 1;
    utterance.onstart = function () {
        setVoiceStatus("Reading the recipe aloud...");
    };
    utterance.onend = function () {
        setVoiceStatus("Finished reading the recipe.");
    };
    window.speechSynthesis.speak(utterance);
}

function stopVoice() {
    if (recognition) {
        recognition.stop();
    }

    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }

    setVoiceStatus("Voice assistant stopped.");
}

function escapeAttribute(value) {
    return String(value || "")
        .replace(/&/g, "&amp;")
        .replace(/"/g, "&quot;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

function getRecipeImageUrls(recipe) {
    const urls = Array.isArray(recipe.image_urls) ? recipe.image_urls : [];

    if (recipe.image_url && !urls.includes(recipe.image_url)) {
        urls.unshift(recipe.image_url);
    }

    return urls.filter(Boolean);
}

function renderRecipeImage(recipe, extraClass = "") {
    const urls = getRecipeImageUrls(recipe);

    if (urls.length === 0) {
        return "";
    }

    return `
        <img
            class="recipe-image ${extraClass}"
            src="${escapeAttribute(urls[0])}"
            alt="${escapeAttribute(recipe.image_alt || recipe.name)}"
            data-image-options="${escapeAttribute(JSON.stringify(urls))}"
            data-image-index="0"
            loading="lazy"
            referrerpolicy="no-referrer"
            onerror="useNextRecipeImage(this)"
        >
    `;
}

function useNextRecipeImage(img) {
    const urls = JSON.parse(img.dataset.imageOptions || "[]");
    const nextIndex = Number(img.dataset.imageIndex || "0") + 1;

    if (nextIndex >= urls.length) {
        img.classList.add("image-fallback");
        img.removeAttribute("onerror");
        return;
    }

    img.dataset.imageIndex = String(nextIndex);
    img.src = urls[nextIndex];
}

function renderNutrition(recipe) {
    if (!recipe.nutrition) {
        return "";
    }

    return `
        <div class="nutrition-pills">
            <span>${recipe.nutrition.calories} kcal</span>
            <span>${recipe.nutrition.protein_g}g protein</span>
            <span>${recipe.nutrition.carbs_g}g carbs</span>
        </div>
        <small>${recipe.nutrition.note || "Estimated per serving"}</small>
    `;
}

function renderFullRecipe(recipe, heading = "") {
    currentRecipe = recipe;
    const imageHtml = renderRecipeImage(recipe, "detail-image");

    return `
        ${heading ? `<h2>${heading}</h2>` : ""}
        <div class="recipe-card">
            ${imageHtml}
            <h2>${recipe.name}</h2>
            <p><b>Cuisine:</b> ${recipe.cuisine}</p>
            <p><b>Flavour:</b> ${recipe.flavour}</p>
            <p><b>Dietary:</b> ${recipe.dietary}</p>
            <p><b>Meal:</b> ${recipe.meal}</p>
            ${renderNutrition(recipe)}

            <h3>Ingredients</h3>
            <ul>
                ${recipe.ingredients.map(i => `<li>${i}</li>`).join("")}
            </ul>

            <h3>Instructions</h3>
            <ol>
                ${recipe.instructions.map(step => `<li>${step}</li>`).join("")}
            </ol>
        </div>
    `;
}

function renderLlmNotice(errorMessage) {
    if (!errorMessage) {
        return "";
    }

    return `
        <div class="recipe-card llm-notice">
            <h3>LLM recipe not shown</h3>
            <p>${errorMessage}</p>
            <small>Dataset recipes are still available below.</small>
        </div>
    `;
}

async function generate() {
    try {
        const dishName = document.getElementById("dishNameInput").value.trim();

        if (ingredientsList.length === 0 && dishName === "") {
            alert("Please enter a dish name or add at least one ingredient.");
            return;
        }

        const dietaryGoal = getSelectedCardValue("dietary");
        const flavour = getSelectedChipValue("flavour");
        const cuisine = getSelectedChipValue("cuisine");
        const meal = getSelectedChipValue("meal");
        const servings = parseInt(document.getElementById("servings").value || "2");
        const extraPrompt = document.getElementById("extraPrompt").value.trim();

        const response = await fetch("http://127.0.0.1:8001/generate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                ingredients: ingredientsList,
                dish_name: dishName,
                preferences: {
                    flavour: flavour,
                    cuisine: cuisine,
                    dietary: dietaryGoal,
                    meal: meal,
                    extra_prompt: extraPrompt
                },
                servings: servings
            })
        });

        const data = await response.json();
        const outputDiv = document.getElementById("output");

        if ((!data.recipes || data.recipes.length === 0) && data.ai_recipe) {
            outputDiv.innerHTML = renderFullRecipe(data.ai_recipe, "OpenAI LLM recipe");
            return;
        }

        if (!data.recipes || data.recipes.length === 0) {
            outputDiv.innerHTML = `<div class="recipe-card"><h3>No matching recipes found for that search.</h3></div>`;
            return;
        }

        if (data.search_type === "dish_name" && data.recipe) {
            const recipe = data.recipe;
            outputDiv.innerHTML = `
                ${data.ai_recipe ? renderFullRecipe(data.ai_recipe, "OpenAI LLM recipe") : renderLlmNotice(data.llm_error)}
                ${renderFullRecipe(recipe, `Best dataset match for "${dishName}"`)}
                <h2>Other close matches</h2>
                ${data.recipes.slice(1).map(recipe => `
                    <div class="recipe-card" onclick="getRecipe(${recipe.id})">
                        ${renderRecipeImage(recipe)}
                        <h3>${recipe.name}</h3>
                        <p><b>Cuisine:</b> ${recipe.cuisine}</p>
                        <p><b>Flavour:</b> ${recipe.flavour}</p>
                        <p><b>Dietary:</b> ${recipe.dietary}</p>
                        <p><b>Meal:</b> ${recipe.meal}</p>
                        ${renderNutrition(recipe)}
                        <small>Tap to view recipe</small>
                    </div>
                `).join("")}
            `;
            setVoiceStatus(`Found ${recipe.name}. Tap Read recipe to hear it.`);
            return;
        }

        const heading = data.search_type === "dish_name"
            ? `Best matches for "${dishName}"`
            : "Recommended recipes";

        outputDiv.innerHTML = `
            ${data.ai_recipe ? renderFullRecipe(data.ai_recipe, "OpenAI LLM recipe") : renderLlmNotice(data.llm_error)}
            <h2>${heading}</h2>
            ${data.recipes.map(recipe => `
                <div class="recipe-card" onclick="getRecipe(${recipe.id})">
                    ${renderRecipeImage(recipe)}
                    <h3>${recipe.name}</h3>
                    <p><b>Cuisine:</b> ${recipe.cuisine}</p>
                    <p><b>Flavour:</b> ${recipe.flavour}</p>
                    <p><b>Dietary:</b> ${recipe.dietary}</p>
                    <p><b>Meal:</b> ${recipe.meal}</p>
                    ${renderNutrition(recipe)}
                    <small>Tap to view recipe</small>
                </div>
            `).join("")}
        `;
    } catch (error) {
        console.error(error);
        document.getElementById("output").innerHTML =
            `<div class="recipe-card"><h3>Backend not running or request failed.</h3></div>`;
    }
}

async function getRecipe(recipeId) {
    try {
        const servings = parseInt(document.getElementById("servings").value || "2");
        const res = await fetch(`http://127.0.0.1:8001/recipe/${recipeId}?servings=${servings}`);
        const recipe = await res.json();

        const outputDiv = document.getElementById("output");

        outputDiv.innerHTML = renderFullRecipe(recipe);
        setVoiceStatus(`Opened ${recipe.name}. Tap Read recipe to hear it.`);
    } catch (error) {
        console.error(error);
    }
}
