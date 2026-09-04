import urllib.request

urls = {
    "dashboard.html": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ6Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpZCiVodG1sXzAwMDY1YWFhNmViY2JhYjkwNzNhZWM1Y2YyMDFmMTA5EgsSBxC_39e4kg8YAZIBIgoKcHJvamVjdF9pZBIUQhIzMjI4MTM0MDUxNjc3MDI4NTA&filename=&opi=89354086",
    "overview.html": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ6Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpZCiVodG1sXzAwMDY1YWFhN2Y2NmQ2NTUwNmZmYzk1NDU0MGI5MmY4EgsSBxC_39e4kg8YAZIBIgoKcHJvamVjdF9pZBIUQhIzMjI4MTM0MDUxNjc3MDI4NTA&filename=&opi=89354086",
    "exceptions.html": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ6Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpZCiVodG1sXzAwMDY1YWFhNzJjMTM1MmMwNzc5YmQ2ZTk1MzQzMzhlEgsSBxC_39e4kg8YAZIBIgoKcHJvamVjdF9pZBIUQhIzMjI4MTM0MDUxNjc3MDI4NTA&filename=&opi=89354086"
}

for filename, url in urls.items():
    print(f"Downloading {filename}...")
    urllib.request.urlretrieve(url, filename)
print("Done!")
