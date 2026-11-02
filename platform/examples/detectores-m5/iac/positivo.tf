# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
resource "aws_security_group" "ssh_abierto" {
  name = "ssh"
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_s3_bucket_acl" "publico" {
  bucket = "fixture"
  acl    = "public-read"
}

resource "aws_s3_bucket_public_access_block" "sin_bloqueo" {
  bucket              = "fixture"
  block_public_acls   = false
}

resource "aws_db_instance" "db" {
  publicly_accessible = true
  storage_encrypted   = false
}

resource "azurerm_storage_account" "sa" {
  https_traffic_only_enabled = false
  min_tls_version            = "TLS1_0"
}

resource "aws_cloudtrail" "trail" {
  enable_log_file_validation = false
}

resource "google_compute_firewall" "rdp" {
  name          = "rdp"
  direction     = "INGRESS"
  source_ranges = ["0.0.0.0/0"]
  allow {
    protocol = "tcp"
    ports    = ["3389"]
  }
}
