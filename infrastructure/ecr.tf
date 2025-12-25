resource "aws_ecr_repository" "fastapi_repo" {
  name                 = "aqi-forecasting-mvp-fastapi"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = false
  }
}
