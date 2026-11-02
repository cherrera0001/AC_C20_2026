# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
data "aws_iam_policy_document" "todo" {
  statement {
    actions   = ["*"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "inline" {
  name   = "inline"
  policy = <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]
}
EOF
}

resource "google_storage_bucket_iam_member" "publico" {
  bucket = "fixture"
  role   = "roles/storage.objectViewer"
  member = "allUsers"
}

resource "google_project_iam_member" "dueno" {
  project = "fixture"
  role    = "roles/owner"
  member  = "user:dueno@example.org"
}

resource "azurerm_role_definition" "comodin" {
  name  = "comodin"
  scope = "/subscriptions/fixture"
  permissions {
    actions = ["*"]
  }
}
