import json 
import pathlib 


def load_json (file_path):
    if file_path.exists():
        with open(file_path, "r") as file:
            data = json.load(file)
            return data
    else:
        return None


def save_json(file_path, data):
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w") as file:
        json.dump(data, file, indent=4)


 