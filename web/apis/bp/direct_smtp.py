import smtplib

my_email = "salesnet8@gmail.com"
password = "iusc pifk cftx aylx"

# Use SMTP_SSL for secure connection
with smtplib.SMTP_SSL("smtp.gmail.com", 465) as connection:
    connection.login(user=my_email, password=password)
    connection.sendmail(
        from_addr=my_email,
        to_addrs="jameschristo962@gmail.com",
        msg="Subject:Welcome\n\nThanks for joining Salesnet, HMM SEEMS TO WORK!"
    )


