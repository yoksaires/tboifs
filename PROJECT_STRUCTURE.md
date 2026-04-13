# Структура проекта

## Общая структура

```
TBOIFS/
├── client/                 # React фронтенд
│   ├── public/            # Статические файлы
│   ├── src/               # Исходный код
│   │   ├── components/    # React компоненты
│   │   ├── utils/         # Утилиты
│   │   └── App.js         # Главный компонент
│   └── package.json
│
├── server/                # Node.js бэкенд
│   ├── database/          # База данных карт
│   ├── game/              # Игровая логика
│   ├── scraper/           # Парсер карт
│   ├── scripts/           # Вспомогательные скрипты
│   └── index.js           # Точка входа сервера
│
├── README.md              # Основная документация
├── INSTALLATION.md        # Инструкция по установке
├── FEATURES.md            # Список функций
└── package.json           # Корневой package.json
```

## Детальное описание

### Client (Фронтенд)

#### Компоненты (`client/src/components/`)

- **GameBoard.js** - Главное игровое поле, управляет расположением всех зон
- **PlayerZone.js** - Зона одного игрока (персонаж, предметы, ресурсы)
- **CentralArea.js** - Центральная область (колоды, магазин, монстры)
- **Card.js** - Компонент карты с отображением изображения и информации
- **DiceRoller.js** - Анимация броска кубика
- **Lobby.js** - Лобби для выбора режима и создания/присоединения к игре
- **TurnControls.js** - Элементы управления ходом
- **GameOverlay.js** - Оверлей окончания игры

#### Утилиты (`client/src/utils/`)

- **localGameLogic.js** - Локальная игровая логика для hot-seat режима

### Server (Бэкенд)

#### Игровая логика (`server/game/`)

- **gameLogic.js** - Основная логика игры:
  - Создание и управление игрой
  - Обработка действий игроков
  - Система ходов и фаз
  - Битвы и победы

#### База данных (`server/database/`)

- **cardDatabase.js** - Управление базой данных карт
- **cards.json** - JSON файл с данными всех карт
- **exampleCards.json** - Примеры карт для тестирования

#### Парсер (`server/scraper/`)

- **foursoulsScraper.js** - Парсер для загрузки карт с foursouls.ru

#### Скрипты (`server/scripts/`)

- **scrapeCards.js** - Скрипт для запуска парсера

#### Основной файл

- **index.js** - Express сервер с Socket.io для мультиплеера

## Потоки данных

### Hot-Seat режим
```
App.js → localGameLogic.js → GameBoard → Components
```

### Онлайн режим
```
App.js → Socket.io → Server (gameLogic.js) → Socket.io → App.js → GameBoard
```

## API Endpoints

- `GET /api/cards` - Получить карты (с фильтрацией по type и set)
- `GET /api/cards/all` - Получить все карты

## Socket.io Events

### Клиент → Сервер
- `join-room` - Присоединение к комнате
- `start-game` - Начало игры
- `game-action` - Игровое действие

### Сервер → Клиент
- `game-state` - Текущее состояние игры
- `game-state-update` - Обновление состояния
- `player-joined` - Игрок присоединился
- `player-left` - Игрок покинул
- `game-started` - Игра началась
- `error` - Ошибка

## Формат данных карты

```javascript
{
  id: string,              // Уникальный ID
  name: string,            // Название
  type: string,            // 'character' | 'treasure' | 'loot' | 'monster' | 'eternal'
  set: string,             // 'Base Game V2' | 'Requiem' | 'Four Souls+ V2'
  imageUrl: string,        // URL изображения
  description: string,     // Описание
  cost: number,            // Стоимость (для сокровищ)
  health: number,          // Здоровье (для монстров/персонажей)
  attack: number,          // Атака
  damage: number,          // Урон (для монстров)
  active: boolean,         // Активный предмет (для сокровищ)
  effect: string,          // Эффект карты
  reward: {                // Награда (для монстров)
    coins: number,
    soul: boolean
  }
}
```

## Формат состояния игры

```javascript
{
  id: string,
  players: Player[],
  currentPlayerIndex: number,
  phase: 'waiting' | 'setup' | 'playing' | 'ended',
  turnPhase: 'activation' | 'loot' | 'action' | 'end',
  monsterDeck: Card[],
  treasureDeck: Card[],
  lootDeck: Card[],
  activeMonsters: Card[],
  shop: Card[],
  turnNumber: number,
  winner: string           // ID победителя (если игра окончена)
}
```

