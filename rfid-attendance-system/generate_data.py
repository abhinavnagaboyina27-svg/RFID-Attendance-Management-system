import json
import base64

first_names = [
    'Abhinav Sai', 'Ananya', 'Bhavani Prasad', 'Chaitanya Krishna', 'Deepthi', 'Dinesh Kumar', 
    'Divya Sri', 'Gopi Chand', 'Harsha Vardhan', 'Hima Bindu', 'Jagadeesh', 'Jahnavi', 
    'Kalyan Chakravarthy', 'Keerthana', 'Kiran Kumar', 'Lakshmi Prasanna', 'Madhav Rao', 'Manasa', 
    'Manoj Naidu', 'Meghana', 'Mohan Krishna', 'Mounika', 'Nagarjuna', 'Navya Sree', 
    'Nikhil Varma', 'Niharika', 'Pavan Kalyan', 'Poojitha', 'Pradeep', 'Pranathi', 
    'Prashanth', 'Pravallika', 'Raghu Ram', 'Rajesh Goud', 'Rakesh', 'Ramya Krishna', 
    'Rohith', 'Sai Charitha', 'Sai Kumar', 'Sai Praneeth', 'Sai Teja', 'Sandeep', 
    'Santosh Kumar', 'Sarath Chandra', 'Sathwika', 'Shashank', 'Shiva Kumar', 'Shravani', 
    'Sneha Latha', 'Srikanth', 'Srinivas', 'Srivani', 'Subba Rao', 'Sujith', 
    'Suma Latha', 'Suresh', 'Surya Prakash', 'Swapna', 'Swathi', 'Tejaswi', 
    'Tharun', 'Uday Kiran', 'Uma Mahesh', 'Vamsi Krishna', 'Varun Teja', 'Veera Venkata', 
    'Venkatesh', 'Vidya Sagar', 'Vijay Kumar', 'Vikas', 'Vinay', 'Vineeth', 
    'Viswanath', 'Vivek', 'Yamini', 'Yaswanth', 'Yugandhar', 'Akhil', 
    'Anusha', 'Bhanu Prasad', 'Chaitanya'
]

last_names = [
    'Reddy', 'Chowdary', 'Varma', 'Naidu', 'Rao', 'Sharma', 'Patel', 'Kasyap', 'Raju', 'Babu'
]

students = []
for i in range(11059, 11140):
    idx = i - 11059
    first = first_names[idx % len(first_names)]
    last = last_names[(idx * 3 + 7) % len(last_names)]
    full_name = first if any(x in first for x in ['Reddy', 'Chowdary', 'Varma', 'Naidu']) else f"{first} {last}"
    roll = f"2025DAMBT{i}"
    uid = f"E280{i}"
    email = f"{roll.lower()}@vvit.net"
    sec = "Section A" if i <= 11099 else "Section B"
    students.append({
        "roll": roll,
        "uid": uid,
        "name": full_name,
        "email": email,
        "department": "DAMBT",
        "section": sec,
        "role": "Student"
    })

print(f"Total students: {len(students)}")
print(f"First: {students[0]['roll']} - {students[0]['name']}")
print(f"Last: {students[-1]['roll']} - {students[-1]['name']}")

# Save json
with open('students.json', 'w') as f:
    json.dump(students, f, indent=2)

# Also get base64 for campus and logo
with open('assets/campus.jpg', 'rb') as f:
    campus_b64 = base64.b64encode(f.read()).decode('utf-8')

with open('assets/logo.png', 'rb') as f:
    logo_b64 = base64.b64encode(f.read()).decode('utf-8')

# Write assets.js
with open('assets.js', 'w') as f:
    f.write(f"const CAMPUS_IMG_B64 = 'data:image/jpeg;base64,{campus_b64}';\n")
    f.write(f"const LOGO_IMG_B64 = 'data:image/png;base64,{logo_b64}';\n")
    f.write(f"const VVIT_STUDENTS = {json.dumps(students, indent=2)};\n")

print("Generated students.json and assets.js successfully!")
