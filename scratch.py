def print_markdown_report(file_path):
    with open(file_path, 'r') as f:
        print(f.read())

if __name__ == "__main__":
    print_markdown_report('markdown_report.md')
