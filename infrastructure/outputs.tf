output "server_public_ip" {
  description = "Public IP address of the production server"
  value       = aws_eip.prod_ip.public_ip
}

output "ssh_command" {
  description = "Command to SSH into the server"
  value       = "ssh -i ${path.module}/generated_key.pem ubuntu@${aws_eip.prod_ip.public_ip}"
}

output "s3_bucket_raw" {
  value = aws_s3_bucket.raw.bucket
}

output "s3_bucket_curated" {
  value = aws_s3_bucket.curated.bucket
}

output "ecr_repo_url" {
  value = aws_ecr_repository.fastapi_repo.repository_url
}
