def dollars(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02}"

if __name__ == "__main__":
    print(dollars(2000))
