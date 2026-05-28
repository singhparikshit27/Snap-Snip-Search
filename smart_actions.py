def get_suggestions(detections):
    if not detections:
        return ["No objects detected. Try another image."]

    suggestions = []

    for obj in detections:
        label = obj["label"].lower()

        if label in ["person", "face"]:
            suggestions.append("Detect emotion or identity from face.")
        elif label in ["laptop", "phone", "mobile"]:
            suggestions.append("Search latest specs or price online.")
        elif label in ["book", "paper", "document"]:
            suggestions.append("Run OCR to extract and summarize content.")
        elif label in ["car", "bike", "vehicle"]:
            suggestions.append("Search for vehicle details or price.")
        elif label in ["plant", "flower", "leaf"]:
            suggestions.append("Identify plant species or check care tips.")
        elif label in ["food", "dish"]:
            suggestions.append("Check recipe or calories.")
        else:
            suggestions.append(f"Search more info about '{label}'.")

    return sorted(set(suggestions))  # Sorted for UI consistency
