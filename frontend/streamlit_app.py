import streamlit as st
import requests

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title = 'Financial Research',
    page_icon = '📊',
    layout = 'wide' 
)

st.title('Financial Research')

st.subheader('Financial Document Intelligence')

st.write(
    'Upload and analyse corporate annual reports '
    'using AI-powered document processing'
)

st.divider()

st.header('Upload Annual Report')

uploaded_file = st.file_uploader('Choose annual report PDF', type = ['pdf'])

if st.button('Upload Document') :
    try : 
        with st.spinner('Uploading and validating PDF...') :
            response = requests.post(
                f'{BACKEND_URL}/documents/upload',
                files = {
                    "file" : (uploaded_file.name, uploaded_file.getvalue(), 'application/pdf')
                },
                timeout = 120
            )

        if response.status_code == 200 :
            result = response.json()
            st.session_state['document_id'] = result['document_id']
            st.session_state['document_filename'] = result['filename']
            st.success('Document uploaded successfully !')
            st.subheader('Document details')
            st.json(result)

        else :
            try :
                error_message = response.json().get("detail", "Upload failed.")
            except ValueError :
                error_message = "Upload failed."
                st.error(error_message)
    except requests.exceptions.RequestException as error :
        st.error(f'Unable to communicate with backend : {error}')

st.divider()

st.header("Process Uploaded Document")

document_id = st.session_state.get("document_id")

if document_id:

    st.write(
        "Selected document:",
        st.session_state["document_filename"]
    )

    st.caption(f"Document ID: {document_id}")

    if st.button("Extract PDF Content"):

        try:

            with st.spinner(
                "Extracting text and detecting tables..."
            ):

                response = requests.post(
                    f"{BACKEND_URL}/documents/"
                    f"{document_id}/process",
                    timeout=600
                )

            if response.status_code == 200:

                result = response.json()

                st.session_state["extraction_result"] = result

                st.success("PDF extraction completed!")

            else:

                st.error(
                    response.json().get(
                        "detail",
                        "Document processing failed."
                    )
                )

        except requests.exceptions.RequestException as error:

            st.error(f"Backend connection error: {error}")


# --------------------------------
# Extraction Results
# --------------------------------

result = st.session_state.get("extraction_result")

if result and result["document_id"] == document_id:

    st.subheader("Extraction Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total PDF Pages",
        result["total_pages"]
    )

    col2.metric(
        "Pages With Text",
        result["text_pages"]
    )

    col3.metric(
        "Pages Without Text",
        result["empty_pages"]
    )

    st.write(
        "Total characters extracted:",
        result["total_characters"]
    )

    st.write(
        "Tables detected:",
        result["total_tables_detected"]
    )

    st.write(
        "Processing status:",
        result["processing_status"]
    )

    st.divider()

    st.subheader("Inspect Extracted Page")

    selected_page = st.number_input(
        "PDF page number",
        min_value=1,
        max_value=max(result["total_pages"], 1),
        value=1,
        step=1
    )

    if st.button("View Extracted Content"):

        try:

            response = requests.get(
                f"{BACKEND_URL}/documents/"
                f"{document_id}/pages",
                params={"page_number": selected_page},
                timeout=30
            )

            if response.status_code == 200:

                pages = response.json()["pages"]

                if pages:

                    page = pages[0]

                    st.write(
                        "Extraction status:",
                        page["extraction_status"]
                    )

                    st.write(
                        "Character count:",
                        page["character_count"]
                    )

                    st.write("Possible headings:")

                    st.write(page["headings"])

                    st.write("Detected tables:")

                    st.json(page["tables"])

                    st.text_area(
                        "Extracted page text",
                        value=page["extracted_text"] or "",
                        height=400
                    )

                else:

                    st.warning("No extracted page found.")

            else:

                st.error("Unable to retrieve extracted page.")

        except requests.exceptions.RequestException as error:

            st.error(f"Backend connection error: {error}")













# if st.button('Check backend connection') :
#     try :
#         response = requests.get(f'{BACKEND_URL}/health', timeout = 5)

#         if response.status_code == 200 :
#             st.success('Backend connected successfully !')
#             st.json(response.json())

#         else :
#             st.error('Backend returned an unexpected error !')

#     except requests.exceptions.RequestException :
#         st.error('Unable to connect to the backend !')