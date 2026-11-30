# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   }
# META }

# MARKDOWN ********************

# # Azure Databricks Lab: Row-Level Security (RLS) and Column Masking
# 
# This notebook creates sample data and demonstrates **Unity Catalog table-level row filters** and **column masks**.
# 
# ## Requirements
# - Unity Catalog enabled.
# - Databricks Runtime / Databricks SQL version that supports row filters and column masks (12.2 LTS or later per current documentation).
# - Permission to create a schema, table, and SQL functions in the selected catalog/schema, plus privileges required to apply the policies.
# 
# > **Important:** Change `CATALOG` below to a Unity Catalog catalog where you have permission to create objects. The notebook defaults to `main`.
# 
# The lab is safe to rerun: it uses `CREATE ... IF NOT EXISTS`, `CREATE OR REPLACE FUNCTION`, and recreates the demo table.


# CELL ********************

# COMMAND ----------
# Configuration: change CATALOG if needed.
CATALOG = "boa_brick"
SCHEMA = "kuldeep"
TABLE = "employee_sales"


print(f"Using: {CATALOG}.{SCHEMA}")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 1. Create the sample Delta table and insert data
# 
# The table deliberately contains:
# - `region` for row-level filtering.
# - `email`, `phone`, and `salary` as sensitive columns for masking.
# 
# For a classroom demo, the data is synthetic.


# CELL ********************

# COMMAND ----------
spark.sql(f"DROP TABLE IF EXISTS `{CATALOG}`.`{SCHEMA}`.`{TABLE}`")

spark.sql(f"""
CREATE TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` (
  employee_id INT,
  employee_name STRING,
  region STRING,
  department STRING,
  email STRING,
  phone STRING,
  salary DECIMAL(12,2),
  sales_amount DECIMAL(12,2)
)
USING DELTA
""")

spark.sql(f"""
INSERT INTO `{CATALOG}`.`{SCHEMA}`.`{TABLE}` VALUES
  (101, 'Aarav Sharma',  'NORTH', 'Sales',   'aarav.sharma@example.com',  '9810010001',  95000.00, 220000.00),
  (102, 'Meera Iyer',    'SOUTH', 'Sales',   'meera.iyer@example.com',    '9820020002', 105000.00, 280000.00),
  (103, 'Kabir Singh',   'NORTH', 'Finance', 'kabir.singh@example.com',   '9830030003', 120000.00,  80000.00),
  (104, 'Ananya Rao',    'SOUTH', 'Finance', 'ananya.rao@example.com',    '9840040004', 125000.00,  95000.00),
  (105, 'Rohan Mehta',   'WEST',  'Sales',   'rohan.mehta@example.com',   '9850050005', 100000.00, 315000.00),
  (106, 'Ishita Gupta',  'EAST',  'HR',      'ishita.gupta@example.com',  '9860060006',  90000.00,  25000.00),
  (107, 'Vihaan Nair',   'WEST',  'Finance', 'vihaan.nair@example.com',   '9870070007', 130000.00, 110000.00),
  (108, 'Diya Kapoor',   'EAST',  'Sales',   'diya.kapoor@example.com',   '9880080008',  98000.00, 260000.00)
""")

display(spark.table(f"{CATALOG}.{SCHEMA}.{TABLE}").orderBy("employee_id"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 2. Check the current Databricks identity
# 
# The policies below use `current_user()`. This makes the security decision at query time based on the querying identity.


# CELL ********************

# COMMAND ----------
display(spark.sql("SELECT current_user() AS current_user"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 3. Create a row-filter function
# 
# For an executable single-user lab, the function accepts one **demo user** as the unrestricted administrator. All other users are mapped to a region deterministically from their login name so that the query visibly filters rows without requiring you to create account groups first.
# 
# For production, replace this demo mapping with an approved entitlement model such as account-group membership or centrally managed ABAC policies.


# CELL ********************

# COMMAND ----------
current_user_value = spark.sql("SELECT current_user()").first()[0]
print("Demo admin identity:", current_user_value)

# Escape any single quote before embedding the identity as a SQL string literal.
admin_literal = current_user_value.replace("'", "''")

spark.sql(f"""
CREATE OR REPLACE FUNCTION `{CATALOG}`.`{SCHEMA}`.region_rls(region_value STRING)
RETURNS BOOLEAN
RETURN
  current_user() = '{admin_literal}'
  OR region_value = CASE pmod(hash(current_user()), 4)
      WHEN 0 THEN 'NORTH'
      WHEN 1 THEN 'SOUTH'
      WHEN 2 THEN 'EAST'
      ELSE 'WEST'
    END
""")

print("Created region_rls()")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 4. Create column-mask functions
# 
# The same demo administrator sees original values. Other users receive masked values.
# 
# A column-mask SQL UDF must return a value compatible with the masked column type.


# CELL ********************

# COMMAND ----------
spark.sql(f"""
CREATE OR REPLACE FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_email(email_value STRING)
RETURNS STRING
RETURN CASE
  WHEN current_user() = '{admin_literal}' THEN email_value
  WHEN email_value IS NULL THEN NULL
  ELSE concat('***@', element_at(split(email_value, '@'), -1))
END
""")

spark.sql(f"""
CREATE OR REPLACE FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_phone(phone_value STRING)
RETURNS STRING
RETURN CASE
  WHEN current_user() = '{admin_literal}' THEN phone_value
  WHEN phone_value IS NULL THEN NULL
  ELSE concat('XXXXXX', right(phone_value, 4))
END
""")

spark.sql(f"""
CREATE OR REPLACE FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_salary(salary_value DECIMAL(12,2))
RETURNS DECIMAL(12,2)
RETURN CASE
  WHEN current_user() = '{admin_literal}' THEN salary_value
  ELSE CAST(NULL AS DECIMAL(12,2))
END
""")

print("Created mask_email(), mask_phone(), and mask_salary()")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 5. Apply the row filter and column masks
# 
# Databricks table-level RLS uses `ALTER TABLE ... SET ROW FILTER`.
# Column masking uses `ALTER TABLE ... ALTER COLUMN ... SET MASK`.


# CELL ********************

# COMMAND ----------
spark.sql(f"""
ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}`
SET ROW FILTER `{CATALOG}`.`{SCHEMA}`.region_rls ON (region)
""")

spark.sql(f"""
ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}`
ALTER COLUMN email SET MASK `{CATALOG}`.`{SCHEMA}`.mask_email
""")

spark.sql(f"""
ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}`
ALTER COLUMN phone SET MASK `{CATALOG}`.`{SCHEMA}`.mask_phone
""")

spark.sql(f"""
ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}`
ALTER COLUMN salary SET MASK `{CATALOG}`.`{SCHEMA}`.mask_salary
""")

print("RLS and column masks applied.")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 6. Query the secured table
# 
# When you run this notebook as the identity that created the demo, that identity is treated as the lab administrator and therefore sees all rows and original values. To demonstrate restricted behavior, grant another test user access to the catalog/schema/table and functions, then have that user run the same SELECT in a separate notebook or SQL editor.
# 
# The row filter is evaluated when rows are fetched. Column masks replace the values returned from masked columns at query time.


# CELL ********************

# COMMAND ----------
display(spark.sql(f"""
SELECT employee_id, employee_name, region, department,
       email, phone, salary, sales_amount
FROM `{CATALOG}`.`{SCHEMA}`.`{TABLE}`
ORDER BY employee_id
"""))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 7. Inspect the table metadata


# CELL ********************

# COMMAND ----------
display(spark.sql(f"DESCRIBE EXTENDED `{CATALOG}`.`{SCHEMA}`.`{TABLE}`"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 8. Optional: grant a test user the minimum lab access
# 
# Uncomment and replace `test.user@example.com` with a real Databricks account user. The policy functions also require `EXECUTE` permission for users who query through the policies.
# 
# Run these grants as an identity that is allowed to grant them.


# CELL ********************

# COMMAND ----------
# TEST_USER = "test.user@example.com"
# safe_test_user = TEST_USER.replace("`", "``")
#
# spark.sql(f"GRANT USE CATALOG ON CATALOG `{CATALOG}` TO `{safe_test_user}`")
# spark.sql(f"GRANT USE SCHEMA ON SCHEMA `{CATALOG}`.`{SCHEMA}` TO `{safe_test_user}`")
# spark.sql(f"GRANT SELECT ON TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` TO `{safe_test_user}`")
# spark.sql(f"GRANT EXECUTE ON FUNCTION `{CATALOG}`.`{SCHEMA}`.region_rls TO `{safe_test_user}`")
# spark.sql(f"GRANT EXECUTE ON FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_email TO `{safe_test_user}`")
# spark.sql(f"GRANT EXECUTE ON FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_phone TO `{safe_test_user}`")
# spark.sql(f"GRANT EXECUTE ON FUNCTION `{CATALOG}`.`{SCHEMA}`.mask_salary TO `{safe_test_user}`")
#
# print("Grants completed for", TEST_USER)


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 9. Optional production-style group pattern
# 
# For a real RLS design, a common approach is to have the UDF inspect the querying user's group membership. The exact group names must already exist in your Databricks account, so the example below is intentionally not executed.
# 
# Example design:
# - `sales_admins` → all regions.
# - `north_sales` → NORTH rows.
# - `south_sales` → SOUTH rows.
# 
# Use your organization's actual groups and access model.


# CELL ********************

# COMMAND ----------
# Example only; adapt account groups before executing.
# CREATE OR REPLACE FUNCTION main.rls_masking_demo.region_rls_by_group(region_value STRING)
# RETURNS BOOLEAN
# RETURN
#   is_account_group_member('sales_admins')
#   OR (is_account_group_member('north_sales') AND region_value = 'NORTH')
#   OR (is_account_group_member('south_sales') AND region_value = 'SOUTH');


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## 10. Optional cleanup
# 
# The commands are commented out so the secured table remains available after the lab.


# CELL ********************

# COMMAND ----------
# Remove policies first if you want to reuse the table without them.
# spark.sql(f"ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` DROP ROW FILTER")
# spark.sql(f"ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` ALTER COLUMN email DROP MASK")
# spark.sql(f"ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` ALTER COLUMN phone DROP MASK")
# spark.sql(f"ALTER TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` ALTER COLUMN salary DROP MASK")
#
# spark.sql(f"DROP TABLE IF EXISTS `{CATALOG}`.`{SCHEMA}`.`{TABLE}`")
# spark.sql(f"DROP FUNCTION IF EXISTS `{CATALOG}`.`{SCHEMA}`.region_rls")
# spark.sql(f"DROP FUNCTION IF EXISTS `{CATALOG}`.`{SCHEMA}`.mask_email")
# spark.sql(f"DROP FUNCTION IF EXISTS `{CATALOG}`.`{SCHEMA}`.mask_phone")
# spark.sql(f"DROP FUNCTION IF EXISTS `{CATALOG}`.`{SCHEMA}`.mask_salary")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# MARKDOWN ********************

# ## What this lab demonstrates
# 
# 1. Creation of a Unity Catalog Delta table.
# 2. Sample-data insertion.
# 3. A SQL scalar UDF returning BOOLEAN for row filtering.
# 4. `SET ROW FILTER` for row-level security.
# 5. SQL UDFs for masking email, phone, and salary.
# 6. `SET MASK` for column-level masking.
# 7. Identity-aware policies with `current_user()`.
# 8. An optional account-group-based production pattern.
# 
# ### Notes
# - Databricks documents row filters and column masks as Unity Catalog controls evaluated at query time.
# - For policies that should apply consistently across many tables, current Databricks guidance recommends ABAC policies rather than configuring each table separately.


# CELL ********************

# Grant SELECT on the first two columns (employee_id, employee_name) to boabrick1
spark.sql(f"GRANT SELECT (employee_id, employee_name) ON TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` TO `boabrick1`")
print("Granted SELECT on employee_id and employee_name to boabrick1")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Deny SELECT on the table to user2
spark.sql(f"DENY SELECT ON TABLE `{CATALOG}`.`{SCHEMA}`.`{TABLE}` TO `user2`")
print("Denied SELECT on table to user2")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
