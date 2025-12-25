# Security Group for the "Single Box" Server
resource "aws_security_group" "server_sg" {
  name        = "${var.project_name}-${var.environment}-sg"
  description = "Security group for Single Box Production Server"
  vpc_id      = module.vpc.vpc_id

  # SSH Access
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"] # TODO: Restrict this to user's IP in production
    description = "SSH access from anywhere (Restrict in Prod)"
  }

  # HTTP Access
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTP access for Nginx"
  }

  # HTTPS Access
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTPS access for Nginx"
  }

  # Airflow Webserver (Optional - better to tunnel via SSH or Nginx Basic Auth)
  # Keeping closed by default for security.

  # Outbound Internet Access
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-sg"
    Environment = var.environment
  }
}

# Key Pair (Generates a new key file locally)
resource "tls_private_key" "pk" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "aws_key_pair" "generated_key" {
  key_name   = "${var.project_name}-${var.environment}-key"
  public_key = tls_private_key.pk.public_key_openssh
}

resource "local_file" "ssh_key_private" {
  content         = tls_private_key.pk.private_key_pem
  filename        = "${path.module}/generated_key.pem"
  file_permission = "0400"
}

# Look up latest Ubuntu 22.04 AMI
data "aws_ami" "ubuntu" {
  most_recent = true
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
  owners = ["099720109477"] # Canonical
}

# The Single Box EC2 Instance
resource "aws_instance" "prod_server" {
  ami           = data.aws_ami.ubuntu.id
  instance_type = "t3.large"
  key_name      = aws_key_pair.generated_key.key_name

  subnet_id                   = module.vpc.public_subnets[0]
  vpc_security_group_ids      = [aws_security_group.server_sg.id]
  associate_public_ip_address = true

  root_block_device {
    volume_size = 150
    volume_type = "gp3"
    encrypted   = true
    tags = {
      Name = "${var.project_name}-${var.environment}-root-volume"
    }
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-server"
    Environment = var.environment
  }
}

# Elastic IP (Static Public IP)
resource "aws_eip" "prod_ip" {
  instance = aws_instance.prod_server.id
  domain   = "vpc"

  tags = {
    Name        = "${var.project_name}-${var.environment}-ip"
    Environment = var.environment
  }
}
