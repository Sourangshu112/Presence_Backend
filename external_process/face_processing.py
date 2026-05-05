import face_recognition
import numpy as np

def register_new_face(uploaded_file):
    """
    Step 1: Process a new face and return its encoding to save in your database.
    """
    # Load the image file directly (works with Flask/Django file upload objects)
    image = face_recognition.load_image_file(uploaded_file)
    
    # Detect all faces and get their encodings
    face_encodings = face_recognition.face_encodings(image)
    
    # Validation
    if len(face_encodings) == 0:
        return {"status": "error", "message": "No face found in the image."}
    elif len(face_encodings) > 1:
        return {"status": "error", "message": "Multiple faces detected. Please upload a solo picture."}
    
    # Extract the single face encoding (it's a numpy array)
    encoding = face_encodings[0]
    
    # Convert the numpy array to a standard Python list so it can be saved
    # If you are using a backend like Django, you can store this list directly 
    # into a JSONField or a PostgreSQL ArrayField attached to the User model.
    encoding_list = encoding.tolist()
    
    return {
        "status": "success", 
        "encoding": encoding_list
    }


def verify_face(uploaded_file, stored_encoding_list):
    """
    Step 2: Compare a newly uploaded image against the user's stored encoding.
    """
    # Load the incoming image from the frontend
    image = face_recognition.load_image_file(uploaded_file)
    incoming_encodings = face_recognition.face_encodings(image)
    
    if len(incoming_encodings) == 0:
        return {"status": "error", "message": "No face detected in the frame."}
    
    # For attendance, we usually just check the largest/first face in the frame
    incoming_encoding = incoming_encodings[0]
    
    # Convert the stored list back into a numpy array for comparison
    stored_encoding = np.array(stored_encoding_list)
    
    # Compare the faces
    # The 'tolerance' parameter dictates how strict the matching is.
    # 0.6 is the default. 0.5 is stricter (better for security/attendance).
    matches = face_recognition.compare_faces([stored_encoding], incoming_encoding, tolerance=0.5)
    
    if matches[0]:
        return {"status": "success", "message": "Face verified! Attendance marked."}
    else:
        return {"status": "error", "message": "Face does not match the registered user."}