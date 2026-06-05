# UltimateOSINT Flutter Web Frontend

Complete Flutter Web application for the UltimateOSINT backend.

## 📁 Projekt-Struktur

```
frontend/
├── lib/
│   ├── main.dart
│   ├── config/
│   │   └── theme.dart
│   ├── models/
│   │   ├── module_type.dart
│   │   ├── scan_request.dart
│   │   ├── scan_response.dart
│   │   └── scan_result.dart
│   ├── providers/
│   │   └── scan_provider.dart
│   ├── screens/
│   │   ├── home_screen.dart
│   │   ├── results_screen.dart
│   │   └── history_screen.dart
│   ├── services/
│   │   ├── osint_service.dart
│   │   └── websocket_service.dart
│   └── widgets/
│       ├── module_selector.dart
│       ├── scan_input.dart
│       ├── scan_progress.dart
│       └── result_card.dart
├── web/
│   └── index.html
├── pubspec.yaml
└── .env
```

## 🚀 Quick Start

### 1. Setup Flutter Project

```bash
# Create Flutter project
flutter create --platforms=web frontend
cd frontend

# Copy generated code files into lib/
# (alle Dart-Files aus vorherigem Output)
```

### 2. Install Dependencies

Ersetze `pubspec.yaml` mit dem generierten Content und dann:

```bash
flutter pub get
```

### 3. Environment Setup

Erstelle `.env` im Root-Verzeichnis:

```bash
# API Configuration
API_URL=http://localhost:8000
WS_URL=ws://localhost:8000

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
```

### 4. Run Development Server

```bash
flutter run -d chrome --dart-define=API_URL=http://localhost:8000
```

App läuft auf: http://localhost:5000 (oder Port den Flutter anzeigt)

## 📦 Dependencies Breakdown

**UI & Styling:**
- `google_fonts` - Professional Typography
- `flutter_svg` - SVG icon support
- `cupertino_icons` - iOS-style icons

**State Management:**
- `provider` - Reactive state management

**Networking:**
- `http` - REST API calls
- `web_socket_channel` - Real-time updates

**Database:**
- `supabase_flutter` - Supabase integration

**Utilities:**
- `intl` - Date/time formatting
- `uuid` - Unique ID generation
- `url_launcher` - Open external links
- `shared_preferences` - Local storage

**Visualization:**
- `fl_chart` - Charts and graphs

**Export:**
- `file_saver` - Download files
- `pdf` - PDF generation

## 🎨 UI Features

### Home Screen
- **Target Input**: Phone/Email/Username/IP/Image URL
- **Module Selector**: Checkboxes für alle 7 Module
- **Deep Scan Toggle**: Enable/disable extended scanning
- **Live Progress**: Real-time WebSocket updates
- **Error Handling**: User-friendly error messages

### Results Screen
- **Module Cards**: Expandable results per module
- **Copy JSON**: Copy raw results to clipboard
- **Export**: PDF or JSON download
- **Stats Display**: Modules count, progress, status

### History Screen
- **Scan List**: All previous scans from Supabase
- **Quick View**: Tap to see full results
- **Time Formatting**: "5m ago", "2h ago", "3d ago"

## 🔧 Key Components

### ScanProvider (State Management)

```dart
// Usage in any widget
final scanProvider = context.watch<ScanProvider>();

// Start scan
await scanProvider.startScan(
  target: '+491701234567',
  modules: [ModuleType.phone, ModuleType.whatsapp],
  deepScan: false,
);

// Access results
final scan = scanProvider.currentScan;
final progress = scanProvider.progress;
final isScanning = scanProvider.isScanning;
```

### OSINTService (API Client)

```dart
final service = OSINTService(baseUrl: 'http://localhost:8000');

// Start scan
final response = await service.startScan(request);

// Get results
final result = await service.getScanResults(scanId);

// Load history
final scans = await service.getRecentScans(limit: 20);
```

### WebSocket (Live Updates)

```dart
final ws = ScanWebSocketService();

ws.connect(scanId, (update) {
  print('Progress: ${update['progress']}%');
  print('Status: ${update['status']}');
});

ws.disconnect();
```

## 🎯 Screen Flow

```
HomeScreen
    ↓ (Start Scan)
Scanning... (with progress bar)
    ↓ (Complete)
Results Preview → ResultsScreen
    ↓ (Back)
HomeScreen → HistoryScreen
    ↓ (Select)
ResultsScreen
```

## 🔐 Environment Variables in Flutter Web

### Option A: Build-time Variables (Recommended)

```bash
flutter build web --dart-define=API_URL=https://api.yourdomain.com --dart-define=SUPABASE_URL=https://your-project.supabase.co
```

Access in code:
```dart
const apiUrl = String.fromEnvironment('API_URL');
```

### Option B: Runtime Configuration

Create `web/config.js`:
```javascript
window.appConfig = {
  apiUrl: 'https://api.yourdomain.com',
  wsUrl: 'wss://api.yourdomain.com',
  supabaseUrl: 'https://your-project.supabase.co',
  supabaseKey: 'your-anon-key'
};
```

Access in `lib/config/env.dart`:
```dart
import 'dart:js' as js;

class Env {
  static String get apiUrl {
    return js.context['appConfig']['apiUrl'];
  }
}
```

## 📱 Responsive Design

The app is optimized for:
- **Desktop**: 1920x1080, 1440x900
- **Tablet**: 1024x768, 768x1024
- **Mobile**: 375x667 (optional - primär Desktop/Web)

Layout adapts via:
```dart
ConstrainedBox(
  constraints: const BoxConstraints(maxWidth: 1200),
  child: content,
)
```

## 🚀 Build & Deploy

### Development Build

```bash
flutter build web --dart-define=API_URL=http://localhost:8000
```

### Production Build (Vercel)

1. **Build Flutter Web:**
```bash
flutter build web \
  --dart-define=API_URL=https://api.yourdomain.com \
  --dart-define=WS_URL=wss://api.yourdomain.com \
  --dart-define=SUPABASE_URL=https://your-project.supabase.co \
  --dart-define=SUPABASE_ANON_KEY=your-key \
  --release
```

2. **Deploy to Vercel:**
```bash
cd build/web
vercel deploy --prod
```

### Alternative: Netlify

```bash
# Build
flutter build web --release

# Deploy
cd build/web
netlify deploy --prod --dir=.
```

## 🎨 Theme Customization

Edit `lib/config/theme.dart`:

```dart
// Change primary color
static const primaryColor = Color(0xFF20808D); // Dein Teal

// Change background
static const backgroundColor = Color(0xFFFCFCF9);

// Change fonts
textTheme: GoogleFonts.poppinsTextTheme(), // Andere Font
```

## 📊 Adding New Modules

1. **Add to ModuleType enum:**
```dart
enum ModuleType {
  // ...existing
  newModule('new_module');
}
```

2. **Add icon in ModuleSelector:**
```dart
IconData _getIcon(ModuleType module) {
  // ...existing
  case ModuleType.newModule:
    return Icons.new_icon;
}
```

3. **Add to ResultCard:**
```dart
IconData _getModuleIcon(String module) {
  // ...existing
  case 'new_module':
    return Icons.new_icon;
}
```

## 🔍 Advanced Features

### Export to PDF

Install additional dependency:
```yaml
dependencies:
  pdf: ^3.10.7
```

Implementation in `results_screen.dart`:
```dart
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

Future<void> _exportPDF() async {
  final pdf = pw.Document();
  
  pdf.addPage(
    pw.Page(
      build: (context) => pw.Column(
        children: [
          pw.Text('UltimateOSINT Scan Results'),
          // Add your results here
        ],
      ),
    ),
  );
  
  final bytes = await pdf.save();
  // Use file_saver to download
}
```

### Charts & Visualization

```dart
import 'package:fl_chart/fl_chart.dart';

Widget _buildChart() {
  return PieChart(
    PieChartData(
      sections: [
        PieChartSectionData(
          value: 40,
          title: 'Phone',
          color: Colors.blue,
        ),
        // More sections
      ],
    ),
  );
}
```

## 🛡️ Security Best Practices

1. **Never commit API keys** - Use environment variables
2. **CORS Configuration** - Backend muss deine Domain erlauben
3. **Input Validation** - Vor API-Calls validieren
4. **Error Handling** - Keine sensitiven Infos in Error-Messages
5. **HTTPS only** - In Production immer HTTPS

## 🐛 Debugging

### Enable Flutter DevTools

```bash
flutter pub global activate devtools
flutter pub global run devtools
```

### Check API Connection

```dart
// In main.dart
void main() async {
  final service = OSINTService();
  final healthy = await service.healthCheck();
  print('API Health: $healthy');
  
  runApp(const UltimateOSINTApp());
}
```

### WebSocket Connection Issues

```dart
// Add logging in websocket_service.dart
_channel!.stream.listen(
  (data) {
    print('WS Received: $data'); // Debug log
    final update = jsonDecode(data);
    onUpdate(update);
  },
  onError: (error) {
    print('WS Error: $error'); // Debug log
  },
);
```

## 📝 File Checklist

Erstelle diese Files in deinem Flutter-Projekt:

### Configuration
- [ ] `pubspec.yaml` - Dependencies
- [ ] `.env` - Environment variables
- [ ] `lib/config/theme.dart` - Theme configuration

### Core App
- [ ] `lib/main.dart` - App entry point

### Models
- [ ] `lib/models/module_type.dart`
- [ ] `lib/models/scan_request.dart`
- [ ] `lib/models/scan_response.dart`
- [ ] `lib/models/scan_result.dart`

### Services
- [ ] `lib/services/osint_service.dart`
- [ ] `lib/services/websocket_service.dart`

### Providers
- [ ] `lib/providers/scan_provider.dart`

### Screens
- [ ] `lib/screens/home_screen.dart`
- [ ] `lib/screens/results_screen.dart`
- [ ] `lib/screens/history_screen.dart`

### Widgets
- [ ] `lib/widgets/module_selector.dart`
- [ ] `lib/widgets/scan_input.dart`
- [ ] `lib/widgets/scan_progress.dart`
- [ ] `lib/widgets/result_card.dart`

## 🚀 Production Deployment Checklist

- [ ] Backend API deployed & running
- [ ] API_URL environment variable set
- [ ] Supabase project created
- [ ] Supabase credentials configured
- [ ] CORS configured on backend
- [ ] Flutter web build optimized (`--release`)
- [ ] Deployed to Vercel/Netlify
- [ ] Custom domain configured (optional)
- [ ] SSL certificate active
- [ ] Analytics integrated (optional)

## 💡 Next Steps

1. ✅ Create Flutter project
2. ✅ Copy all Dart files
3. ✅ Install dependencies (`flutter pub get`)
4. ✅ Configure environment variables
5. ✅ Test locally with backend
6. 🎨 Customize theme/branding
7. 📊 Add charts/visualizations
8. 🚀 Deploy to production

**Alle Code-Files findest du im vorherigen Chat-Output. Copy-paste sie einfach in die entsprechenden Ordner.**

Ready to deploy? 🚀
