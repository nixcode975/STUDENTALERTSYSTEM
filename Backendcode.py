import gspread
from oauth2client.service_account import ServiceAccountCredentials
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- CONFIGURATION ---
SHEET_NAME = 'impetusgdg' 
SENDER_EMAIL = 'events927392@gmail.com'
APP_PASSWORD = 'ospihtwuyduizwve' # From Google Account App Passwords

# --- 1. CONNECT TO GOOGLE SHEETS ---
def connect_to_sheets():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
    client = gspread.authorize(creds)
    sheet = client.open(SHEET_NAME)
    return sheet

# --- 2. EMAIL SENDING FUNCTION ---
def send_email(recipient_email, recipient_name, event_details):
    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = recipient_email
    msg['Subject'] = f"New Opportunity Alert: {event_details['Opportunities']}"

    body = f"""
    Hi {recipient_name},

    A new event matching your interests is coming up!

    Event: {event_details['Opportunities']}
    Category: {event_details['Category']}
    Deadline: {event_details['Deadline']}
    
    Don't miss out!
    """
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"Email sent to {recipient_email}")
        return True
    except Exception as e:
        print(f"Failed to send to {recipient_email}: {e}")
        return False

# --- 3. MAIN LOGIC ---
def main():
    sheet = connect_to_sheets()
    
    # Get all records from both tabs
    students_sheet = sheet.worksheet("Students")
    events_sheet = sheet.worksheet("Events")
    
    students_data = students_sheet.get_all_records()
    events_data = events_sheet.get_all_records()

    # Loop through events to find unsent ones
    # Note: Using enumerate to keep track of row number for updating 'Status'
    for i, event in enumerate(events_data):
        
        # Check if the 'Status' column exists or is empty
        # We assume the row index i corresponds to row i+2 in sheets (header is row 1)
        current_status = event.get('Status', '')
        
        if current_status.lower() == 'sent':
            continue  # Skip events that are already processed

        print(f"Processing Event: {event['Opportunities']}")
        
        emails_sent_count = 0

        # Loop through students to find matches
        for student in students_data:
            
            # LOGIC 1: Check Year Matching
            # We convert both to string to ensure compatibility (e.g. "3" vs 3)
            student_year = str(student['Year'])
            eligible_year = str(event['Eligible Year'])
            
            # Logic: If eligible year is 'All' or matches the student's year
            if eligible_year.lower() != 'all' and student_year not in eligible_year:
                continue

            # LOGIC 2: Check Interest Matching
            # Assuming 'Interested Events' is comma separated like "Coding, Sports"
            student_interests = student['Interested Events']
            event_category = event['Category']
            
            if event_category in student_interests:
                # MATCH FOUND! Send Email
                success = send_email(student['Email'], student['Name'], event)
                if success:
                    emails_sent_count += 1

        # After processing all students for this event, mark event as Sent
        # Cell coordinates: Row = i + 2 (because data starts at row 2), Column = 5 (Status)
        # Adjust column index based on where you put 'Status' header
        events_sheet.update_cell(i + 2, 5, "Sent") 
        print(f"Finished event '{event['Opportunities']}'. Emails sent: {emails_sent_count}")

if __name__ == "__main__":
    main()