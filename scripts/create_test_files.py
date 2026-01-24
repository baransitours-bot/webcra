"""
Create sample test files for upload testing
"""

from pathlib import Path

# Create test directory
test_dir = Path("data/test_files")
test_dir.mkdir(parents=True, exist_ok=True)

print("Creating test files...")
print("=" * 60)

# 1. Text file
text_file = test_dir / "immigration_guide.txt"
text_file.write_text("""
CANADA WORK VISA GUIDE

Overview:
Canada offers several pathways for foreign workers to obtain work permits.
The most common types are:

1. Temporary Foreign Worker Program (TFWP)
   - Requires Labour Market Impact Assessment (LMIA)
   - Processing time: 4-6 weeks
   - Fee: $1,000 CAD
   - Valid for: Up to 2 years

2. International Mobility Program (IMP)
   - No LMIA required for certain categories
   - Processing time: 2-4 weeks
   - Fee: $255 CAD
   - Valid for: Varies by program

Requirements:
- Valid passport
- Job offer from Canadian employer
- Proof of qualifications
- Medical examination (if required)
- Police clearance certificate

Application Process:
1. Obtain job offer
2. Employer applies for LMIA (if required)
3. Submit work permit application
4. Attend biometrics appointment
5. Wait for decision
6. Travel to Canada

Important Notes:
- Processing times vary by country
- Some occupations are exempt from LMIA
- Family members may be eligible for dependent permits
- Work permit does not guarantee permanent residence

For more information: www.canada.ca/en/immigration
""")
print(f"✓ Created: {text_file}")

# 2. CSV file
csv_file = test_dir / "visa_data.csv"
csv_file.write_text("""
Visa Type,Country,Category,Processing Time,Fee,Requirements
Work Permit,Canada,Work,4-6 weeks,$1000,"Job offer, LMIA, Passport"
Student Visa,Canada,Study,8-12 weeks,$150,"Acceptance letter, Proof of funds"
Visitor Visa,Canada,Tourist,2-4 weeks,$100,"Passport, Travel itinerary"
Express Entry,Canada,Work,6 months,Free,"CRS score, Language test, Education"
Provincial Nominee,Canada,Work,4-6 months,$1500,"Provincial nomination, Experience"
""")
print(f"✓ Created: {csv_file}")

# 3. Markdown file (will be processed as text)
md_file = test_dir / "visa_requirements.md"
md_file.write_text("""
# Visa Requirements - Australia

## Skilled Worker Visa (Subclass 482)

### Eligibility
- Minimum 2 years relevant work experience
- English language proficiency (IELTS 5.0 minimum)
- Valid skills assessment
- Employer sponsorship

### Processing
- **Timeline:** 3-5 months
- **Cost:** AUD $1,265 - $2,645
- **Validity:** Up to 4 years

### Documents Required
1. Passport (valid for 6+ months)
2. Skills assessment certificate
3. Employment references
4. English test results (IELTS/PTE/TOEFL)
5. Health insurance
6. Police clearance

### Application Steps
1. Find sponsor employer
2. Obtain skills assessment
3. Take English test
4. Lodge online application
5. Attend health examination
6. Provide biometrics
7. Wait for decision

### Additional Information
- Family members can be included
- Pathway to permanent residence available
- Condition 8107 may apply (work limitations)

Contact: www.homeaffairs.gov.au
""")
print(f"✓ Created: {md_file}")

# 4. HTML file (will be processed as text)
html_file = test_dir / "immigration_info.html"
html_file.write_text("""
<!DOCTYPE html>
<html>
<head>
    <title>UK Immigration Guide</title>
</head>
<body>
    <h1>United Kingdom - Skilled Worker Visa</h1>

    <h2>Overview</h2>
    <p>The Skilled Worker visa allows you to come to the UK to do an eligible job
    with an approved employer.</p>

    <h2>Key Requirements</h2>
    <ul>
        <li>Certificate of Sponsorship from licensed employer</li>
        <li>Job on eligible occupations list</li>
        <li>Minimum salary threshold: £26,200 per year</li>
        <li>English language requirement: B1 level</li>
        <li>Sufficient funds: £1,270 minimum</li>
    </ul>

    <h2>Processing Details</h2>
    <table>
        <tr><td>Processing Time:</td><td>3 weeks (outside UK)</td></tr>
        <tr><td>Application Fee:</td><td>£625 - £1,423</td></tr>
        <tr><td>Healthcare Surcharge:</td><td>£624 per year</td></tr>
        <tr><td>Duration:</td><td>Up to 5 years</td></tr>
    </table>

    <h2>Application Process</h2>
    <ol>
        <li>Get job offer from licensed sponsor</li>
        <li>Receive Certificate of Sponsorship</li>
        <li>Apply online</li>
        <li>Provide biometric information</li>
        <li>Submit supporting documents</li>
        <li>Attend interview (if required)</li>
        <li>Receive decision</li>
    </ol>
</body>
</html>
""")
print(f"✓ Created: {html_file}")

print("=" * 60)
print(f"\nTest files created in: {test_dir.absolute()}")
print("\nYou can now upload these files in the Manual Upload page:")
print("1. immigration_guide.txt - Simple text file")
print("2. visa_data.csv - CSV with structured data")
print("3. visa_requirements.md - Markdown format")
print("4. immigration_info.html - HTML content")
print("\nAll files contain valid immigration data for testing.")
