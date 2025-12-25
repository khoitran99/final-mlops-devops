resource "aws_glue_catalog_database" "aqi" {
  name        = replace("${var.project_name}_${var.environment}_db", "-", "_")
  description = "Database for AQI forecasting MVP"
}
