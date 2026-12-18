output "public_ip" {
  description = "Server IP address"
  value       = aws_instance.app.public_ip
}

output "website_url" {
  description = "Open this in your browser (wait 3-5 minutes after apply for first start-up)"
  value       = "http://${aws_instance.app.public_ip}"
}
