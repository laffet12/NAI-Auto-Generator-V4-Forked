import os
import io
import base64
import onnxruntime as ort
import csv
from PIL import Image
import numpy as np
import requests
import shutil

from logger import get_logger

logger = get_logger()

DEFAULT_MODEL = "wd-v1-4-moat-tagger-v2"
LIST_MODEL = ("wd-v1-4-moat-tagger-v2",
              "wd-v1-4-convnext-tagger-v2", "wd-v1-4-convnext-tagger",
              "wd-v1-4-convnextv2-tagger-v2", "wd-v1-4-vit-tagger-v2",
              "wd-swinv2-tagger-v3")


def download_file(url, dst):
    try:
        with requests.get(url, stream=True, timeout=60) as response:
            if response.status_code == 200:
                with open(dst, 'wb') as f:
                    response.raw.decode_content = True
                    shutil.copyfileobj(response.raw, f)
                return True
            else:
                logger.error(f"Failed to download file from {url}. Status code: {response.status_code}")
                return False
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        return False


def create_folder_if_not_exists(foldersrc):
    if not os.path.exists(foldersrc):
        os.makedirs(foldersrc)


def convert_src_to_imagedata(img_path, quality=100):
    if not os.path.isfile(img_path):
        raise FileNotFoundError(f"Image file not found: {img_path}")
    img = Image.open(img_path)
    buf = io.BytesIO()
    img.save(buf, format='png', quality=quality)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


class DanbooruTagger():
    def __init__(self, models_dir):
        self.models_dir = models_dir
        self.options = {
            "model_name": DEFAULT_MODEL,
            "threshold": 0.35,
            "character_threshold": 0.85,
            "replace_underscore": True,
            "trailing_comma": False,
            "exclude_tags": ""
        }

    def get_installed_models(self):
        create_folder_if_not_exists(self.models_dir)
        return list(filter(lambda x: x.endswith(".onnx"), os.listdir(self.models_dir)))

    def _parse_csv(self, csv_path, replace_underscore):
        """Parse tag CSV file and return category-indexed tag data.

        Returns dict with keys:
            - tags: list of tag name strings
            - rating_indices: list of int indices for rating tags (category "9")
            - general_indices: list of int indices for general tags (category "0")
            - character_indices: list of int indices for character tags (category "4")
        """
        tags = []
        rating_indices = []
        general_indices = []
        character_indices = []

        with open(csv_path, encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader)  # Skip header row
            idx = 0
            for row in reader:
                if len(row) < 3:
                    continue
                category = row[2]
                tag_name = row[1]
                if replace_underscore:
                    tag_name = tag_name.replace("_", " ")
                tags.append(tag_name)

                if category == "9":
                    rating_indices.append(idx)
                elif category == "0":
                    general_indices.append(idx)
                elif category == "4":
                    character_indices.append(idx)

                idx += 1

        # Auto-detect format: if no category "9" found, use v2 contiguous-block logic
        if not rating_indices:
            # v2 format: find first "0" and first "4" positions for contiguous blocks
            general_start = general_indices[0] if general_indices else 0
            character_start = character_indices[0] if character_indices else len(tags)

            # In v2 format, rating is everything before general_start
            rating_indices = list(range(0, general_start))
            # general is from general_start to character_start
            general_indices = list(range(general_start, character_start))
            # character is from character_start to end
            character_indices = list(range(character_start, len(tags)))

        return {
            "tags": tags,
            "rating_indices": rating_indices,
            "general_indices": general_indices,
            "character_indices": character_indices,
        }

    def _preprocess_v2(self, image, target_size):
        """Preprocess image for v2 model inference.

        Preserves the original v2 pipeline: ratio-based resize → pad to square → BGR → float32.

        Args:
            image: PIL Image
            target_size: int, the target height/width (from model input shape)

        Returns:
            numpy array of shape (1, target_size, target_size, 3), dtype float32, BGR channel order
        """
        # Reduce to max size and pad with white
        ratio = float(target_size) / max(image.size)
        new_size = tuple([int(x * ratio) for x in image.size])
        image = image.resize(new_size, Image.LANCZOS)
        square = Image.new("RGB", (target_size, target_size), (255, 255, 255))
        square.paste(
            image, ((target_size - new_size[0]) // 2, (target_size - new_size[1]) // 2))

        image = np.array(square).astype(np.float32)
        image = image[:, :, ::-1]  # RGB -> BGR
        image = np.expand_dims(image, 0)
        return image

    def _preprocess_v3(self, image, target_size):
        """Preprocess image for v3 model inference.

        Args:
            image: PIL Image in any mode (RGBA, RGB, etc.)
            target_size: int, the target height/width (from model input shape)

        Returns:
            numpy array of shape (1, target_size, target_size, 3), dtype float32, BGR channel order
        """
        # Step 1: Alpha compositing (if RGBA) or RGB conversion
        if image.mode == "RGBA":
            canvas = Image.new("RGBA", image.size, (255, 255, 255))
            canvas.alpha_composite(image)
            image = canvas.convert("RGB")
        else:
            image = image.convert("RGB")

        # Step 2: Pad to square using max dimension of original image, white fill, centered
        w, h = image.size
        max_dim = max(w, h)
        pad_left = (max_dim - w) // 2
        pad_top = (max_dim - h) // 2
        padded_image = Image.new("RGB", (max_dim, max_dim), (255, 255, 255))
        padded_image.paste(image, (pad_left, pad_top))

        # Step 3: Resize to target_size x target_size using LANCZOS
        padded_image = padded_image.resize((target_size, target_size), Image.LANCZOS)

        # Step 4: Convert RGB to BGR channel order
        image_array = np.asarray(padded_image, dtype=np.float32)
        image_array = image_array[:, :, ::-1]

        # Step 5: Cast to float32 (already done above), preserve 0-255 range

        # Step 6: Add batch dimension
        image_array = np.expand_dims(image_array, 0)

        return image_array

    def tag(self, image):
        model_name = self.options['model_name']
        threshold = self.options['threshold']
        character_threshold = self.options['character_threshold']
        replace_underscore = self.options['replace_underscore']
        trailing_comma = self.options['trailing_comma']
        exclude_tags = self.options['exclude_tags']

        if model_name.endswith(".onnx"):
            model_name = model_name[0:-5]
        installed = self.get_installed_models()
        if not any(model_name + ".onnx" in s for s in installed):
            logger.warning(f"Model not installed: {model_name}")
            return None

        name = os.path.join(self.models_dir, model_name + ".onnx")
        try:
            model = ort.InferenceSession(
                name, providers=ort.get_available_providers())
        except Exception as e:
            logger.error(f"Failed to load model '{model_name}': {e}")
            return None

        input_meta = model.get_inputs()[0]
        target_size = input_meta.shape[1]

        # Parse CSV with auto-detection
        csv_path = os.path.join(self.models_dir, model_name + ".csv")
        parsed = self._parse_csv(csv_path, replace_underscore)
        tags = parsed["tags"]
        general_indices = parsed["general_indices"]
        character_indices = parsed["character_indices"]

        # Determine model version: v3 has explicit rating category "9" in CSV
        # Simple heuristic: check if model name contains "v3" pattern
        is_v3 = "tagger-v3" in model_name

        # Preprocess image based on model version
        try:
            if is_v3:
                image_array = self._preprocess_v3(image, target_size)
            else:
                image_array = self._preprocess_v2(image, target_size)
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            return None

        # Run inference
        try:
            label_name = model.get_outputs()[0].name
            probs = model.run([label_name], {input_meta.name: image_array})[0]
        except Exception as e:
            logger.error(f"Error during inference: {e}")
            return None

        # Map probabilities to tags
        result = list(zip(tags, probs[0]))

        # Filter general and character tags by thresholds
        general = [result[i] for i in general_indices if result[i][1] > threshold]
        character = [result[i] for i in character_indices if result[i][1] > character_threshold]

        # Combine: character tags first, then general tags
        all_tags = character + general

        # Apply exclude list filtering
        remove = [s.strip() for s in exclude_tags.lower().split(",")]
        all_tags = [tag for tag in all_tags if tag[0].lower().strip() not in remove]

        # Escape parentheses and join
        res = ("" if trailing_comma else ", ").join(
            (item[0].replace("(", "\\(").replace(")", "\\)") +
             (", " if trailing_comma else ""))
            for item in all_tags)

        return res

    def download_model(self, model):
        installed = self.get_installed_models()
        if any(model + ".onnx" in s for s in installed):
            logger.info(f"Model already installed: {model}")
            return True

        url = f"https://huggingface.co/SmilingWolf/{model}/resolve/main/"
        is_success = download_file(
            f"{url}model.onnx",
            os.path.join(self.models_dir, f"{model}.onnx"))
        is_success = is_success and download_file(
            f"{url}selected_tags.csv",
            os.path.join(self.models_dir, f"{model}.csv"))

        return is_success


if __name__ == '__main__':
    dt = DanbooruTagger(r'D:\Dev\Workspace\Python\NAI-Auto-Generator\models')

    is_success = dt.download_model("wd-v1-4-moat-tagger-v2")

    logger.info(f"Download success: {is_success}")

    result = dt.tag(Image.open("no_image.png"))

    logger.info(f"Tag result: {result}")
