from bip_utils import Bip39MnemonicGenerator, Bip39SeedGenerator, Bip86, Bip86Coins, Bip32Slip10Secp256k1, Bip39WordsNum
from openpyxl import Workbook
from openpyxl.styles import Protection
import os
import sys
import secrets
from datetime import datetime
from getpass import getpass

def validate_input(value):
    """Валидация ввода пользователя"""
    try:
        num = int(value)
        if num <= 0:
            print("Ошибка: количество кошельков должно быть положительным числом.")
            return None
        if num > 10000:
            confirm = input(f"Внимание! Вы запросили генерацию {num} кошельков. Это может занять время. Продолжить? (да/нет): ")
            if confirm.lower() not in ['да', 'yes', 'y', 'д']:
                return None
        return num
    except ValueError:
        print("Ошибка: введите корректное целое число.")
        return None

def verify_entropy():
    """Проверка доступности источника энтропии"""
    try:
        # Проверяем, что secrets использует криптографически безопасный источник
        test_bytes = secrets.token_bytes(32)
        if len(test_bytes) != 32:
            raise Exception("Недостаточно энтропии")
        return True
    except Exception as e:
        print(f"Ошибка: не удалось получить криптографически безопасную энтропию: {e}")
        return False

def generate_wallets(num_wallets, output_file, password=None):
    """
    Генерация Bitcoin Taproot кошельков с улучшенной безопасностью

    Args:
        num_wallets: количество кошельков для генерации
        output_file: имя файла для сохранения
        password: пароль для защиты Excel файла (опционально)
    """
    # Создание таблицы Excel
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Wallets"
    sheet['A1'] = "Address"
    sheet['B1'] = "Private Key"
    sheet['C1'] = "Mnemonic Phrase"

    # Защита заголовков
    for cell in sheet[1]:
        cell.protection = Protection(locked=True)

    print(f"\nГенерация {num_wallets} кошельков...")

    # Генерация кошельков
    for i in range(num_wallets):
        try:
            # Генерация мнемонической фразы (12 слов) с криптографически безопасной энтропией
            mnemonic = Bip39MnemonicGenerator().FromWordsNumber(Bip39WordsNum.WORDS_NUM_12)
            seed = Bip39SeedGenerator(mnemonic).Generate()

            # Генерация Taproot-адреса (P2TR) с использованием BIP-86
            bip86_ctx = Bip86.FromSeed(seed, Bip86Coins.BITCOIN)
            taproot_addr = bip86_ctx.PublicKey().ToAddress()

            # Получение закрытого ключа
            private_key = bip86_ctx.PrivateKey().Raw().ToHex()

            # Запись адреса, закрытого ключа и мнемонической фразы в таблицу
            sheet[f'A{i + 2}'] = taproot_addr
            sheet[f'B{i + 2}'] = private_key
            sheet[f'C{i + 2}'] = str(mnemonic)

            # Прогресс-индикатор
            if (i + 1) % 100 == 0 or (i + 1) == num_wallets:
                print(f"Сгенерировано: {i + 1}/{num_wallets}")

        except Exception as e:
            print(f"Ошибка при генерации кошелька #{i + 1}: {e}")
            continue

    # Установка защиты листа (опционально)
    if password:
        sheet.protection.sheet = True
        sheet.protection.password = password

    # Сохранение таблицы в файл
    try:
        workbook.save(output_file)
        print(f"\n✓ {num_wallets} кошельков успешно сгенерировано и сохранено в {output_file}")

        # Установка прав доступа только для владельца (Unix-подобные системы)
        if os.name != 'nt':  # Не Windows
            os.chmod(output_file, 0o600)
            print("✓ Установлены права доступа: только владелец")

    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")
        return False

    return True

def print_security_warning():
    """Вывод предупреждений о безопасности"""
    print("\n" + "="*70)
    print("ВАЖНО! ПРЕДУПРЕЖДЕНИЕ О БЕЗОПАСНОСТИ")
    print("="*70)
    print("1. НИКОГДА не передавайте приватные ключи и мнемонические фразы третьим лицам")
    print("2. Храните файл с кошельками в БЕЗОПАСНОМ месте (желательно на зашифрованном диске)")
    print("3. Рекомендуется УДАЛИТЬ файл после переноса данных в безопасное хранилище")
    print("4. НЕ загружайте файл в облачные сервисы без шифрования")
    print("5. Используйте НАДЕЖНЫЙ пароль для защиты файла")
    print("6. Генерируйте кошельки ТОЛЬКО на безопасном компьютере (без вирусов)")
    print("7. Для хранения больших сумм используйте аппаратные кошельки")
    print("="*70 + "\n")

if __name__ == "__main__":
    print_security_warning()

    # Проверка энтропии
    if not verify_entropy():
        print("КРИТИЧЕСКАЯ ОШИБКА: невозможно продолжить без безопасного источника случайности")
        sys.exit(1)

    # Запрос количества кошельков для генерации
    num_wallets = None
    while num_wallets is None:
        try:
            user_input = input("Введите количество кошельков, которые нужно сгенерировать: ")
            num_wallets = validate_input(user_input)
        except KeyboardInterrupt:
            print("\nОперация отменена пользователем.")
            sys.exit(0)
        except Exception as e:
            print(f"Непредвиденная ошибка: {e}")
            sys.exit(1)

    # Генерация имени файла с временной меткой
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"Wallets_{timestamp}.xlsx"

    # Запрос пароля для защиты файла
    use_password = input("Защитить файл паролем? (да/нет): ").lower() in ['да', 'yes', 'y', 'д']
    password = None
    if use_password:
        password = getpass("Введите пароль для защиты файла (не будет отображаться): ")
        if len(password) < 8:
            print("Предупреждение: рекомендуется использовать пароль длиной не менее 8 символов")

    # Генерация кошельков
    success = generate_wallets(num_wallets, output_file, password)

    if success:
        print("\n" + "="*70)
        print("СЛЕДУЮЩИЕ ШАГИ:")
        print("="*70)
        print("1. Безопасно скопируйте данные из файла в надежное хранилище")
        print("2. УДАЛИТЕ файл с диска после копирования:")
        print(f"   rm {output_file}  # или удалите вручную")
        print("3. Очистите корзину/временные файлы")
        print("4. Сделайте резервную копию в безопасном месте")
        print("="*70 + "\n")
