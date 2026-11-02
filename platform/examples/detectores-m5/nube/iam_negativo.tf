# FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
data "aws_iam_policy_document" "lectura" {
  statement {
    actions   = ["s3:GetObject"]
    resources = ["arn:aws:s3:::fixture/*"]
  }
  # actions = ["*"]
}

data "aws_iam_policy_document" "bucket_org" {
  statement {
    principals {
      type        = "AWS"
      identifiers = ["*"]
    }
    actions   = ["s3:GetObject"]
    resources = ["arn:aws:s3:::fixture/*"]
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalOrgID"
      values   = ["o-fixture"]
    }
  }
}

resource "google_project_iam_member" "lector" {
  project = "fixture"
  role    = "roles/viewer"
  member  = "user:lector@example.org"
}
