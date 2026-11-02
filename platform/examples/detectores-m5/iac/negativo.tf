# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
resource "aws_security_group" "interno" {
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/8"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "lb_publico" {
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # c4a:ignore balanceador público intencional
  }
}

resource "aws_s3_bucket_acl" "privado" {
  bucket = "fixture"
  # acl  = "public-read"
  acl    = "private"
}

/*
resource "aws_db_instance" "viejo" {
  publicly_accessible = true
}
*/

resource "aws_db_instance" "db" {
  publicly_accessible = false
  storage_encrypted   = true
}
