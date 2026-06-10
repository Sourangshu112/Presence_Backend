import face_recognition
import numpy as np
from PIL import Image, ImageOps

def register_new_face(uploaded_file):
    try:
        img = Image.open(uploaded_file)
        img = ImageOps.exif_transpose(img)
        image = np.array(img.convert("RGB"))
    except Exception as e:
        return {"status": "error", "message": f"Invalid image file. Details: {str(e)}"}
    face_encodings = face_recognition.face_encodings(image)
    if len(face_encodings) == 0:
        return {"status": "error", "message": "No face found in the image."}
    elif len(face_encodings) > 1:
        return {"status": "error", "message": "Multiple faces detected. Please upload a solo picture."}
    encoding = face_encodings[0]
    encoding_list = encoding.tolist()
    return {
        "status": "success", 
        "encoding": encoding_list
    }


def verify_face(uploaded_file, stored_encoding_list):
    try:
        # 1. Correct the mobile orientation bug using Pillow
        img = Image.open(uploaded_file)
        img = ImageOps.exif_transpose(img)
        image_array = np.array(img.convert("RGB"))
        incoming_encodings = face_recognition.face_encodings(image_array)
        if not incoming_encodings:
            return False
        stored_encoding = np.array(stored_encoding_list)
        for incoming_encoding in incoming_encodings:
            matches = face_recognition.compare_faces([stored_encoding], incoming_encoding, tolerance=0.5)
            if matches[0]:
                return True  # Match found    
        return False  # No matching face found in the image
    except Exception:
        return False
    

if __name__ == "__main__":
    result = register_new_face("image1.jpg")
    print(result)