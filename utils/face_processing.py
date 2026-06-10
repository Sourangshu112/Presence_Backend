import face_recognition
import numpy as np

def register_new_face(uploaded_file):
    image = face_recognition.load_image_file(uploaded_file)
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
    image = face_recognition.load_image_file(uploaded_file)
    incoming_encodings = face_recognition.face_encodings(image)
    if len(incoming_encodings) == 0:
        return {"status": "error", "message": "No face detected in the frame."}
    incoming_encoding = incoming_encodings[0]
    stored_encoding = np.array(stored_encoding_list)
    matches = face_recognition.compare_faces([stored_encoding], incoming_encoding, tolerance=0.5)   
    if matches[0]:
        return True
    else:
        return False