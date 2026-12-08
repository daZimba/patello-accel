# Patello Accel

Aplicativo desktop para ler o acelerômetro **LIS2DH12** via porta serial (USB/COM),
mostrar os eixos X, Y e Z em tempo real e gravar os dados em Excel (.xlsx).

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```powershell
python main.py
```

1. Escolha a porta COM (botão **Atualizar** relista as portas) e o baudrate
   (lista com valores comuns ou digite qualquer valor).
2. **Conectar** → o gráfico começa a ser atualizado.
3. **Iniciar gravação** → **Parar e salvar** abre o diálogo para salvar o `.xlsx`
   (sugestão padrão em `data/`).

A porta `SIMULADOR` gera dados falsos para testar sem o hardware.

## Formato de entrada

Uma leitura por linha; linhas fora do padrão são ignoradas:

```
X: 0.41  Y: -1.24  Z: -9.59  Magnitude: 9.68
```

## Excel gerado

- Aba **Dados**: Data/Hora, Tempo (s), X, Y, Z, Magnitude (m/s²)
  (dividida em `Dados_1`, `Dados_2`… se passar de ~1 milhão de linhas).
- Aba **Info**: porta, baudrate, nº de amostras, início/fim, duração, taxa média.

## Estrutura

```
main.py                      # ponto de entrada
patello_accel/
  models.py                  # dataclass Sample
  parser.py                  # regex que interpreta cada linha
  serial_reader.py           # thread de leitura serial + simulador
  excel_writer.py            # exportação .xlsx (openpyxl)
  gui/
    main_window.py           # janela: conexão, gravação, valores atuais
    plot_widget.py           # gráfico em tempo real (pyqtgraph)
tests/                       # pytest: parser e Excel
data/                        # arquivos .xlsx gerados
```

## Testes

```powershell
pytest
```
