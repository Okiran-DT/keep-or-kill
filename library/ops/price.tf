locals { cents = 2000 }
output "dollars" { value = format("%.2f", local.cents / 100) }
