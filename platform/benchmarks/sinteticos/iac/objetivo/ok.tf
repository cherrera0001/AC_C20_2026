resource "aws_s3_bucket" "b" {
  bucket = "datos"
  acl    = "private"
}
