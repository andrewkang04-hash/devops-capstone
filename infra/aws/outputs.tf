output "public_ip" {
  description = "Public IP of the k3s server"
  value       = aws_instance.k3s.public_ip
}

output "ssh_command" {
  description = "Command to log in to the server"
  value       = "ssh ubuntu@${aws_instance.k3s.public_ip}"
}

output "app_url" {
  description = "Where the app is served once deployed"
  value       = "http://${aws_instance.k3s.public_ip}/"
}
