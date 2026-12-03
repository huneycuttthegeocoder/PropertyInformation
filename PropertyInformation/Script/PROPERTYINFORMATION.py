import shutil
import sys
import traceback
from pathlib import Path
import json
import yaml           

import arcpy
arcpy.env.overwriteOutput = True                                
#arcpy.env.parallelProcessingFactor = "66%"

                               
#Import Custom Modules from CustomModules repo (Repos must have be in the same root folder to work.  Adjust the parcel level if needed)
cusMods_dir = Path(__file__).resolve(strict=True).parents[5]
print (cusMods_dir)
sys.path.append(str(cusMods_dir) + "\\CustomModules\\Production") #this is how I had my repos set up
from CustomModules.Script import cusArc, cusEmail, cusLogging


#Set relative path
current_dir = Path(__file__).resolve(strict=True).parents[1]
print(current_dir)

# Set Config file
with open(str(current_dir) +"\\Script\\config.yaml") as stream:
    configYaml = (yaml.safe_load(stream))                 

#Set Logging Parameters
level = configYaml["Logging"]["PRODLoggingLevels"]
#level = configYaml["Logging"]["SetupLoggingLevels"]
cusLogging.mainLogger("PROPERTYINFORMATION.py", level, str(current_dir) + "\\Logs\\PROPERTYINFORMATION.txt")
cusLogging.mainLogger.logger.critical("Starting")
print (level)

#SET STANDARD EMAIL PARAMETERS
sender = configYaml["Email"]["sender"]
priority = configYaml["Email"]["priority"]
recp = configYaml["Email"]["recp"]
subject= configYaml["Email"]["subject"]                                                

#Set connections (PROD)
#PROD connections
WORKConn = str(current_dir) + "\\Data\\PROPERTY_INFORMATION.gdb"
DBConn = configYaml["PROD_DBConnections"]["DBConn"]

# Testing connections
#-------------Test Conn Start-------------------------------------------------------
# WORKConn = str(current_dir) + "\\Data\\PROPERTY_INFORMATION.gdb" 
# DBConn = configYaml["TEST_DBConnections"]["DBConn"] #Test Connection   



##Setting up Working database and Backup
try:
    shutil.rmtree(str(current_dir) + "\\Data\\PROPERTY_INFORMATION_BACKUP.gdb")
    cusLogging.mainLogger.logger.debug("Removed PROPERTY_INFORMATION_BACKUP.gdb")
    shutil.move(str(current_dir) + "\\Data\\PROPERTY_INFORMATION.gdb", str(current_dir) + "\\Data\\PROPERTY_INFORMATION_BACKUP.gdb")
    cusLogging.mainLogger.logger.debug("Replaced PROPERTY_INFORMATION_BACKUP.gdb with current PROPERTY_INFORMATION.gdb")
except:
    cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue Backing up FGDB" + "\n\n" + traceback.format_exc())
    cusLogging.mainLogger.logger.critical("Issue Backing up FGDB; traceback: "  + str(traceback.format_exc()).replace("\n", ""))
    sys.exit()
#Create new FGDB
try:
    arcpy.CreateFileGDB_management(str(current_dir) + "\\Data", 'PROPERTY_INFORMATION')
    cusLogging.mainLogger.logger.debug("Successfully created new PROPERTY_INFORMATION.gdb")
except:
    cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue Creating FGDB" + "\n\n" + traceback.format_exc())
    cusLogging.mainLogger.logger.critical("Issue Creating FGDB; traceback: "  + str(traceback.format_exc()).replace("\n", ""))
    sys.exit()


##Copying parcels and addresses to work database
try:
    arcpy.FeatureClassToGeodatabase_conversion(DBConn + '\\Parcels', WORKConn)
    DropFields = ['created_user', 'created_date', 'last_edited_user', 'last_edited_date'] #if you have editor tracking
    arcpy.DeleteField_management(WORKConn + "\\Parcels", DropFields)
    arcpy.FeatureClassToGeodatabase_conversion(DBConn + '\\Addresses', WORKConn)
    arcpy.DeleteField_management(WORKConn + "\\Addresses", DropFields)
    
    ##Spatial Join Addresses to Parcels with a one to many
    arcpy.SpatialJoin_analysis(WORKConn + '\\Addresses', WORKConn + '\\Parcels', WORKConn + '\\ADDRESSES_PARCELS', 'JOIN_ONE_TO_MANY')
    cusLogging.mainLogger.logger.debug("Completed: Spatial Join Addresses to Parcels with a one to many")
    
    ##Get all parcels with out addresses
    PARCELS_NOADDRESSES = arcpy.SelectLayerByLocation_management(WORKConn + '\\Parcels', 'INTERSECT', WORKConn + '\\ADDRESSES_PARCELS', '', 'NEW_SELECTION','INVERT')
    arcpy.CopyFeatures_management(PARCELS_NOADDRESSES, WORKConn + '\\PARCELS_NOADDRESSES_GEO')
    cusLogging.mainLogger.logger.debug("Completed: Get all parcels with out addresses, copyFeature function")
    
    ##Convert non-addressed parcels to points and merge with addresses
    arcpy.FeatureToPoint_management(WORKConn + '\\PARCELS_NOADDRESSES_GEO', WORKConn + '\\PARCELS_NOADDRESSES_GEOPOINT')
    arcpy.Merge_management([WORKConn + '\\PARCELS_NOADDRESSES_GEOPOINT', WORKConn + '\\ADDRESSES_PARCELS'], WORKConn + '\\PARCEL_CENT0')
    cusLogging.mainLogger.logger.debug("Completed: Converted non-addressed parcels to points and merge with addresses")
    
    ##Tag data with "NO PARCEL" or "NO ADDRESS"
    with arcpy.da.UpdateCursor(WORKConn + '\\PARCEL_CENT0', 'TAX_ACCT',"GPIN IS NULL") as cursor:
        for row in cursor:
            row[0] = 'NO PARCEL'
            cursor.updateRow(row)
    with arcpy.da.UpdateCursor(WORKConn + '\\PARCEL_CENT0', 'GPIN',"GPIN IS NULL") as cursor:
        for row in cursor:
            row[0] = 'NO PARCEL'
            cursor.updateRow(row)
    with arcpy.da.UpdateCursor(WORKConn + '\\PARCEL_CENT0', 'FULL_ADD',"FULL_ADD IS NULL") as cursor:
        for row in cursor:
            row[0] = 'NO ADDRESS'
            cursor.updateRow(row)
    cusLogging.mainLogger.logger.debug("Completed: Tag data with NO PARCEL or NO ADDRESS")
 
    ##Create PROPERTYINFOKEY
    arcpy.AddField_management(WORKConn + '\\PARCEL_CENT0', 'PROPERTYINFOKEY', 'TEXT', '', '', '300', 'PROPERTYINFOKEY')
    arcpy.CalculateField_management(WORKConn + '\\PARCEL_CENT0', 'PROPERTYINFOKEY', '!GPIN! +"-"+!FULL_ADD!', 'PYTHON3')
    cusLogging.mainLogger.logger.debug("Completed: Create PROPERTYINFOKEY in PARCEL_CENT0")
                                                                                       

    ##Add Geometry fields
    arcpy.RepairGeometry_management(WORKConn + '\\PARCEL_CENT0')                                                            
    arcpy.AddGeometryAttributes_management(WORKConn + '\\PARCEL_CENT0', 'POINT_X_Y_Z_M', '', '', '')
    AlterFields = ['POINT_X', 'POINT_Y']
    NewFields = ['SP_X', 'SP_Y']
    for i in range(len(AlterFields)):
        arcpy.AlterField_management(WORKConn + '\\PARCEL_CENT0', AlterFields[i], NewFields[i], NewFields[i])

    arcpy.AddField_management(WORKConn + '\\PARCEL_CENT0', 'LONG', 'DOUBLE')
    arcpy.AddField_management(WORKConn + '\\PARCEL_CENT0', 'LAT', 'DOUBLE')
    arcpy.CalculateGeometryAttributes_management(WORKConn + '\\PARCEL_CENT0', [['LONG', 'POINT_X'], ['LAT', 'POINT_Y']], coordinate_system='4326')
    cusLogging.mainLogger.logger.debug("Completed: Add Geometry fields in PARCEL_CENT0")                                                                                        

    ##Clean up fields
    DropFields = ['ORIG_FID', 'DATE_', 'LRSN', 'TAX_NUM', 'OBJECTID_1', 'Join_Count', 'TARGET_FID', 'JOIN_FID', 'TAX_ACCT_1', 'GPIN_1', 'DATE1', 'MOD_DATE_12', 'TAX_NUM_1', 'LRSN_1', 'BUFF_DIST', 'X_COORD', 'Y_COORD']
    arcpy.DeleteField_management(WORKConn + '\\PARCEL_CENT0', DropFields)
    arcpy.AlterField_management(WORKConn + '\\PARCEL_CENT0', "MOD_DATE", "PARCEL_MOD_DATE", "PARCEL_MOD_DATE")
    arcpy.AlterField_management(WORKConn + '\\PARCEL_CENT0', "MOD_DATE_1", "ADDRESS_MOD_DATE", "ADDRESS_MOD_DATE")
    cusLogging.mainLogger.logger.debug("Completed: clean up fields in PARCEL_CENT0")    
    
    ##SPATIAL JOIN 1 - DB\\PRECINCTS
    try:
        cusArc.PropInfoJoin(WORKConn + '\\PARCEL_CENT0', DBConn + '\\Precincts', WORKConn + '\\PARCEL_CENT1', ['Join_Count', 'TARGET_FID', 'AREA', 'PERIMETER', 'PRECINCTS', 'PRECINCTS1', 'ELECTION', 'ELECTION_I','SUPWARD', 'WARD', 'NAME_1', 'NAME_2', 'created_user', 'created_date', 'last_edited_user', 'last_edited_date', 'X_COORD', 'Y_COORD'], ['PRECNAME', 'POLLPLACE', 'PRECNUM', 'POLLADDRESS', 'ADDRESSNUM', 'ADDRESSSTR'], ['ELECPRECNAME', 'ELECPOLLPLACE', 'ELECPRECNUM', 'ELECPOLLADDRESS', 'ELECPOLLADDRESSNUM', 'ELECPOLLADDRESSSTR'])
        cusLogging.mainLogger.logger.debug("Completed: SPATIAL JOIN 1 - DB\\PRECINCTS")
    except:
        cusLogging.mainLogger.logger.critical("Failed Spatial Join: SPATIAL JOIN 1 - DB\\PRECINCTS" + str(traceback.format_exc()).replace("\n", ""))
        cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue SPATIAL JOIN 1 - DB\\PRECINCTS" + "\n\n" + traceback.format_exc())
        sys.exit()

    ####### REPEAT SPATIAL JOINS #########
 
    ##FIELD CLEAN UP - some field examples
    NeededFields = ['OBJECTID', 'Shape', 'TAX_ACCT', "PARCEL_MOD_DATE", 'GPIN', 'HSE_NUM', 'STREET', 'STATUS', 'PRE_DIR', 'PRE_TYPE', 'ST_NAME', 'ST_TYPE', 'SUF_DIR', 'FULL_ADD', 'MUN','REC_NO', 'REC_DATE', 'CON_LEVEL', 'ADDRESS_MOD_DATE', 'VALIDATE', 'ADDRKEY', 'PROPERTYINFOKEY', 'SP_X', 'SP_Y', 'LONG', 'LAT', 'ELECPRECNAME', 'ELECPOLLPLACE', 'ELECPRECNUM', 'ELECPOLLADDRESS', 'ELECPOLLADDRESSNUM', 'ELECPOLLADDRESSSTR']
    for fields in arcpy.ListFields(WORKConn + '\\PARCEL_CENT1'):
        if fields.name not in NeededFields:
            DropFields = [fields.name]
            arcpy.DeleteField_management(WORKConn + '\\PARCEL_CENT1',DropFields)
    cusLogging.mainLogger.logger.debug("Completed: FIELD CLEAN UP, PARCEL_CENT1")
 
    #RENAME PARCEL_CENT46 to PROPERTY_INFORMATION
    arcpy.Rename_management(WORKConn + '\\PARCEL_CENT1', WORKConn + '\\PROPERTY_INFORMATION')
    cusLogging.mainLogger.logger.debug("Completed: RENAME PARCEL_CENT1 to PROPERTY_INFORMATION")
    
except:
    print(traceback.format_exc())
    cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue with processing data" + "\n\n" + traceback.format_exc())
    cusLogging.mainLogger.logger.debug("There is issue with data processing")
    cusLogging.mainLogger.logger.critical("Issue with processing data; traceback: "  + str(traceback.format_exc()).replace("\n", ""))
    sys.exit()

try:
    PICopyE, PICopyU = cusArc.ObjectCopy(DBConn + '\\PROPERTY_INFORMATION_BACKUP', DBConn + '\\PROPERTY_INFORMATION', WORKConn + '\\PROPERTY_INFORMATION', 80000)
    if PICopyE:
        messageE = ' '.join(map(str, PICopyE))
        cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue Copying PROPERTY_INFORMATION to DB" + messageE)
                                                                                                                              
        cusLogging.mainLogger.logger.critical("Issue Copying PROPERTY_INFORMATION to DB" + messageE.replace("\n", ""))
    if PICopyU:
        messageU = ' '.join(map(str, PICopyU))
        cusEmail.SendEmail_mail(sender, '1', recp, subject, "Issue Copying PROPERTY_INFORMATION to DB" + messageU)
        cusLogging.mainLogger.logger.debug("ssue Copying PROPERTY_INFORMATION to DB" + messageE.replace("\n", ""))                                                                                                                            
        cusLogging.mainLogger.logger.critical("Issue Copying PROPERTY_INFORMATION to DB" + messageE.replace("\n", ""))
    
except:
    cusEmail.SendEmail_mail(sender, priority, recp, subject, "Issue copying data to DB" + "\n\n" + traceback.format_exc())
    cusLogging.mainLogger.logger.critical("Issue copying data to DB: "  + str(traceback.format_exc()).replace("\n", ""))
    cusLogging.mainLogger.logger.debug("Issue copying data to DB: "  + str(traceback.format_exc()).replace("\n", ""))

