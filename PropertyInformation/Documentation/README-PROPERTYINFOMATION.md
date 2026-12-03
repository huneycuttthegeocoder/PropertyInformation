# PROPERTYINFOMRATION

This script was created to aggregate addresses and parcels into one feature class while joining various feature classes that are a one-to-one relationship to Parcels or Addresses.

Parcels without addresses are represented with the centroid of the parcel.

```python
Custom spatial join function:

def PropInfoJoin(in1, in2, out1, DropFields = None, AlterFields = None, NewFields = None):
    """
    Function to Spatial Join, Drop fields, and/or alter field names

        Inputs:
            in1: target_features

            in2: join_features

            out1: out_feature_class, also used in Drop Fields and Alter Fields function

            DropFields : List of fields to remove

            AlterFields: List of fields to have field name changed

            NewFields: New field names of those that are in AlterFields
    """
    arcpy.SpatialJoin_analysis(in1, in2, out1)
    if DropFields:
        for dfields in DropFields:
            arcpy.DeleteField_management(out1, DropFields)
    else:
        pass
    if AlterFields:
        for i in range(len(AlterFields)):
            arcpy.AlterField_management(out1, AlterFields[i], NewFields[i], NewFields[i])
    else:
        pass
```

## Getting Started

This script uses Python 3 on an Anaconda Environment and is ran nightly.

### Prerequisites

Python 3 is needed to run this script. It is recommended to use the Python 3 that is installed with ESRI's ArcGIS PRO Software.

**Python Modules**

```python
import shutil
import sys
import traceback
from pathlib import Path

import arcpy


#Import Custom Modules from CustomModules repo

cusMods_dir = Path(__file__).resolve(strict=True).parents[4]
sys.path.append(str(cusMods_dir) + "\\CustomModules\\Main")
from CustomModules.Script import cusArc, cusEmail
```

**Folder Structure (Script is Relative Path applicable)**

```text
PROPERTYINFORMATION/
    Data/
        PROPERTY_INFORMATION.gdb/
        PROPERTY_INFORMATION_BACKUP.gdb/
    Documentation/
        README.md
    Script/
        PROPERTYINFORMATION.py
```

## Installing

1. Set up folder structure:

```text
PROPERTYINFORMATION/
    Data/
        PROPERTY_INFORMATION.gdb/
        PROPERTY_INFORMATION_BACKUP.gdb/
    Documentation/
        README.md
    Script/
        PROPERTYINFORMATION.py
```

2. Link to SDE, FGDB, Server, and Folder connections:

```text
Configure yaml file
```

3. Run `Setup.py` script to set up file geodatabases.


## Running the full script

The script is now able to run using the full script using Python 3 via ArcGIS Pro.

## Built With

* [ArcGIS Pro 2.4 +](https://www.esri.com/en-us/arcgis/products/arcgis-pro/overview) - Software
* [Python 3.6.8](https://www.python.org/downloads/release/python-368/) - Code Language

## Versioning

## Authors

* **Daniel Huneycutt**

## Trouble Shooting & Tips

* If you are adding a new join make sure you include the fields needed into the `Needed Fields`.
