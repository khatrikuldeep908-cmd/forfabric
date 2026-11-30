# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "8e4c171b-70da-4a07-9179-1db2c8295f64",
# META       "default_lakehouse_name": "kullakehouse333",
# META       "default_lakehouse_workspace_id": "d66779c6-36f1-4577-bce8-d86af7213e55",
# META       "known_lakehouses": [
# META         {
# META           "id": "8e4c171b-70da-4a07-9179-1db2c8295f64"
# META         },
# META         {
# META           "id": "98ab2e13-5e74-46fc-bb3b-013709655206"
# META         }
# META       ]
# META     }
# META   }
# META }

# MARKDOWN ********************

# # Welcome to your new notebook
# # Type here in the cell editor to add code!
# THis notebook is for sample test 

# CELL ********************

df = spark.read.format("csv").option("header","true").load("Files/f1/sales.csv")
# df now is a Spark DataFrame containing CSV data from "Files/f1/sales.csv".
display(df)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

df = spark.read.parquet("abfss://forallofus@onelake.dfs.fabric.microsoft.com/secondlakehouse.Lakehouse/Files/userdata1.parquet")
# df now is a Spark DataFrame containing parquet data from "abfss://forallofus@onelake.dfs.fabric.microsoft.com/secondlakehouse.Lakehouse/Files/userdata1.parquet".
display(df)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# MAGIC %%sql


# METADATA ********************

# META {
# META   "language": "sparksql",
# META   "language_group": "synapse_pyspark"
# META }
