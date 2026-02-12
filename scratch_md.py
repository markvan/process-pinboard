# You need to install the md-to-text library for this script to work:
# pip install md-to-text

from md_to_text import md_to_text

def format_markdown_to_plaintext(file_path):
    """
    Reads a Markdown file, converts it to formatted plain text,
    and prints the result.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        
        plain_text = md_to_text(markdown_content)
        
        print(plain_text)

    except FileNotFoundError:
        print(f"Error: The file at {file_path} was not found.")
    except ImportError:
        print("Error: The 'md-to-text' library is not installed.")
        print("Please install it by running: pip install md-to-text")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    format_markdown_to_plaintext('markdown_report.md')
