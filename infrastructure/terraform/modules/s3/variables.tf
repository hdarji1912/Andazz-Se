variable "bucket_name" {
  type = string
}

variable "cors_allowed_origins" {
  type    = list(string)
  default = ["http://localhost:5173"]
}

variable "audio_expiration_days" {
  type    = number
  default = 7
}

variable "transcript_expiration_days" {
  type    = number
  default = 30
}

variable "force_destroy" {
  type    = bool
  default = false
}
