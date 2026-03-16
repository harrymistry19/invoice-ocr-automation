def process_all_invoices():

#     files = os.listdir(INPUT_DIR)

#     file_map = {}

#     for file in files:

#         name, ext = os.path.splitext(file)
#         ext = ext.lower()

#         if ext in (".jpg",".jpeg",".png"):
#             file_map.setdefault(name,{})["image"] = file

#         elif ext == ".pdf":
#             file_map.setdefault(name,{})["pdf"] = file

#     for name, types in sorted(file_map.items()):

#         if "image" in types:
#             selected = types["image"]
#         else:
#             selected = types["pdf"]

#         path = os.path.join(INPUT_DIR,selected)

#         print("\nProcessing:",path)

#         extract_text(path)

#         convert_text_to_json()