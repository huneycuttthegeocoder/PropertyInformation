from pathlib import Path
import arcpy
import traceback

#current_dir = Path.cwd().parents[0]
current_dir = Path(__file__).resolve(strict=True).parents[1]
print(current_dir)
arcpy.CreateFileGDB_management(str(current_dir) + "\\Data", 'PROPERTY_INFORMATION')
arcpy.CreateFileGDB_management(str(current_dir) + "\\Data", 'PROPERTY_INFORMATION_BACKUP')

