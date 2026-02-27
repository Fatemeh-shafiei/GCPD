# گزارش پروژه درس برنامه‌نویسی وب

**دانشکده مهندسی کامپیوتر**  
**پاییز ۱۴۰۴**

---

## اعضای تیم

| نام و نام خانوادگی | شماره دانشجویی |
|-------------------|----------------|
| فاطمه شفیعی | ۴۰۲۱۱۰۸۸۷ |
| بهار برقابی | ۴۰۲۱۱۱۰۳۴ |
| حسین خوانساری | ۴۰۱۱۰۵۸۸۳ |

---

## فهرست مطالب

| ردیف | عنوان |
|-----|-------|
| ۱ | [معرفی پروژه](#معرفی-پروژه) |
| ۲ | [قراردادهای توسعه](#قراردادهای-توسعه) |
| ۳ | [مدیریت پروژه](#مدیریت-پروژه) |
| ۴ | [موجودیت‌های کلیدی سیستم](#موجودیت‌های-کلیدی-سیستم) |
| ۵ | [پکیج‌های NPM استفاده‌شده](#پکیج‌های-npm-استفاده‌شده) |
| ۶ | [نمونه کدهای تولید شده با هوش مصنوعی](#نمونه-کدهای-تولید-شده-با-هوش-مصنوعی) |
| ۷ | [نقاط قوت و ضعف هوش مصنوعی](#نقاط-قوت-و-ضعف-هوش-مصنوعی) |
| ۸ | [تحلیل نیازمندی‌ها](#تحلیل-نیازمندی‌ها) |

---

## معرفی پروژه

### مقدمه

این پروژه یک سیستم مدیریت پرونده‌های پلیس مبتنی بر وب برای اداره پلیس شهر گاتهام (GCPD) است. این سیستم امور اداره پلیس شامل ایجاد پرونده، مدیریت ادله، تحقیقات، بازجویی‌ها و فرآیندهای دادگاه را اتوماته می‌کند.

### استک پروژه

| لایه | فناوری |
|------|--------|
| فرانت‌اند | React 19 + TypeScript + Vite + TailwindCSS |
| بک‌اند | Django REST Framework (DRF) |
| دیتابیس | PostgreSQL |
| دیپلوی | Docker & Docker Compose |

### ویژگی‌های کلیدی

- کنترل دسترسی مبتنی بر نقش (RBAC) با مدیریت پویای نقش‌ها
- داشبورد ماژولار بر اساس نقش کاربر
- برد کارآگاهی تعاملی با قابلیت Drag-and-Drop
- مدیریت چرخه حیات پرونده از شکایت تا دادگاه
- دسته‌بندی و مدیریت ادله
- سیستم تعقیب فشرده با محاسبه پاداش
- یکپارچه‌سازی درگاه پرداخت برای وثیقه و جریمه

---

## قراردادهای توسعه

### ساختار شاخه‌های Git

```
main (پایدار و آماده تحویل)
├── feature/نام-ویژگی
├── bug/نام-باگ
└── refactor/نام-بازنویسی
```

**قوانین شاخه‌ها:**

| شاخه | کاربرد |
|------|--------|
| `main` | شاخه اصلی و پایدار |
| `feature/*` | ویژگی‌های جدید (ایجاد از main) |
| `bug/*` | رفع باگ (ایجاد از main) |
| `refactor/*` | بازنویسی کد (ایجاد از main) |

هر شاخه توسط یک عضو تیم مدیریت می‌شود.

### گردش کار

۱. ایجاد شاخه از `main`  
۲. پیاده‌سازی تغییرات و کامیت  
۳. بازبینی کد توسط اعضای تیم  
۴. ادغام با `main` پس از تأیید  

### فرمت پیام کامیت

```
<نوع>: <توضیح کوتاه>
```

**انواع کامیت:**

| نوع | کاربرد |
|-----|--------|
| `feat` | ویژگی جدید |
| `fix` | رفع باگ |
| `docs` | تغییرات مستندات |
| `style` | تغییرات استایل کد |
| `refactor` | بازنویسی کد |
| `test` | افزودن یا تغییر تست |
| `chore` | تغییرات ابزار و وابستگی‌ها |

**قوانین:**
- یک نوع در هر کامیت
- حالت امری ("add" نه "added")
- حداکثر ۵۰ کاراکتر برای توضیح
- بدون نقطه در انتها

**نمونه کامیت‌ها:**

```bash
feat: add detective board drag-and-drop
fix: resolve case status transition bug
docs: update API documentation
refactor: optimize evidence queries
test: add authentication tests
```

### قراردادهای استایل کد

**بک‌اند (Python/Django):**

| مورد | قرارداد |
|------|--------|
| متغیرها و توابع | `snake_case` |
| کلاس‌ها | `PascalCase` |
| ثابت‌ها | `UPPER_CASE` |
| استاندارد | PEP 8 |
| تایپ | Type Hints |

**فرانت‌اند (React/TypeScript):**

| مورد | قرارداد |
|------|--------|
| متغیرها و توابع | `camelCase` |
| کامپوننت‌ها | `PascalCase` |
| ابزارها | ESLint + Prettier |
| استاندارد | Airbnb JavaScript Style Guide |

---

## مدیریت پروژه

### رویکرد مدیریت وظایف

| مرحله | توضیح |
|-------|-------|
| ۱. برنامه‌ریزی اولیه | بررسی مشترک نیازمندی‌های پروژه |
| ۲. طراحی مدل | طراحی مشارکتی موجودیت‌های دیتابیس |
| ۳. توسعه موازی | توسعه همزمان فرانت‌اند و بک‌اند |
| ۴. هماهنگی منظم | هماهنگی قراردادها و اینترفیس‌های API |
| ۵. بازبینی کد | بازبینی هم‌تیمی قبل از ادغام در main |

### تیم و تقسیم وظایف

پروژه توسط یک تیم ۳ نفره توسعه داده شده است. شرح وظایف هر یک از اعضای تیم به شرح زیر می‌باشد:

#### فاطمه شفیعی
- **توسعه Backend (هسته اصلی)**: پیاده‌سازی معماری اصلی پروژه، طراحی و پیاده‌سازی مدل‌های Cases، Suspect، Payments
- **مدیریت دسترسی‌ها (RBAC)**: پیاده‌سازی سیستم نقش‌محور و سطح‌بندی دسترسی‌ها برای نقش‌های مختلف (پلیس، کارآگاه، قاضی و ...)
-  طراحی و پیاده‌سازی اندپوینت‌های اصلی (Case Management، Suspect Arrest، Payments)
- **تست‌نویسی**: نوشتن تست‌های جامع برای بخش‌های مختلف backend شامل تست‌های case, suspect, assignment
- **مستندسازی**: تهیه مستندات Swagger برای API‌ها و مستندسازی معماری پروژه
- **مدیریت وظایف پس‌زمینه**: پیاده‌سازی وظایف Celery برای به‌روزرسانی خودکار وضعیت‌ها

#### حسین خوانساری
- **توسعه Frontend**: پیاده‌سازی رابط کاربری با React و Vite
- **طراحی Dashboard**: ایجاد داشبورد مدیریت با صفحات Home، Dashboard و Case Management
- **یکپارچه‌سازی با Backend**: اتصال فرانت‌اند به APIها و مدیریت احراز هویت (JWT)
- **مدیریت وضعیت (State Management)**: پیاده‌سازی منطق bootstrapAuth و مدیریت توکن‌ها
- **کامپوننت‌های UI**: طراحی کامپوننت‌های قابل استفاده مجدد (Skeletons, Masonry layout)
-  کانتینرایز کردن پروژه برای استقرار آسان

#### بهار برقبانی
- 
- **توسعه Full-stack**: فعالیت همزمان در فرانت‌اند و بک‌اند
- **سیستم Complaints**: طراحی و پیاده‌سازی کامل فرآیند ثبت و بررسی شکایات
- **مدیریت دسترسی‌ها (RBAC)**: پیاده‌سازی سیستم نقش‌محور و سطح‌بندی دسترسی‌ها برای نقش‌های مختلف (پلیس، کارآگاه، قاضی و ...)
- **مدیریت Evidence**: پیاده‌سازی مدل‌ها و APIهای مربوط به مدارک و ادله
- **سیستم پاداش (Rewards)**: پیاده‌سازی فرآیند پاداش برای suspects
- **پنل ادمین**: تنظیم و سفارشی‌سازی پنل مدیریت جنگو برای Complaint، Interrogation و Accounts
- **تست End-to-End**: تست سناریوهای کامل (Pretrial flow, Complaint submission)
- **مدیریت دسترسی‌ها**: همکاری در پیاده‌سازی سیستم permissions و groups

#### همکاری‌های مشترک
- **Debugging**: رفع باگ‌های مشترک بین فرانت‌اند و بک‌اند توسط تمام اعضا
- **Code Review**: بازبینی کدها از طریق Pull Requestها
- **مشارکت در معماری**: طراحی معماری کلی پروژه با همفکری تیم
- **ادغام (Merge)**: مدیریت mergeهای مختلف بین شاخه‌های feature

### ابزارهای استفاده‌شده

| ابزار | کاربرد |
|-------|--------|
| Git/GitHub | کنترل نسخه و همکاری |
| Docker | کانتینری‌سازی برای محیط توسعه یکپارچه |
| Postman | تست API |
| Figma | طرح‌های اولیه UI/UX |

---

## موجودیت‌های کلیدی سیستم

### ۱. User (کاربر)

**هدف:** موجودیت اصلی احراز هویت و مجوز

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `username` | string | نام کاربری یکتا |
| `email` | string | ایمیل یکتا |
| `national_id` | string | کد ملی یکتا |
| `phone` | string | شماره تلفن یکتا |
| `role_id` | FK | ارجاع به Role |
| `first_name`, `last_name` | string | نام و نام خانوادگی |

---

### ۲. Role (نقش)

**هدف:** کنترل دسترسی مبتنی بر نقش پویا بدون تغییر کد

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `name` | string | نام نقش (کادت، کارآگاه، گروهبان و ...) |
| `group_id` | OneToOne | گروه جانگو برای مجوزها |
| `is_exclusive` | boolean | آیا نقش منحصر به فرد است |

---

### ۳. Case (پرونده - انتزاعی)

**هدف:** موجودیت مرکزی برای تمام تحقیقات پلیس

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `title`, `description` | string, text | عنوان و توضیحات پرونده |
| `status` | string | وضعیت فعلی پرونده |
| `detective_id`, `sergeant_id`, `captain_id` | FK | مسئولین پرونده |
| `complainant_ids` | M2M | شاکیان پرونده |
| `occurred_at`, `location` | datetime, string | زمان و مکان وقوع |

---

### ۴. Complaint (شکایت)

**هدف:** ورودی اولیه پرونده از شهروندان

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `complainant_ids` | M2M | شاکیان |
| `text`, `location` | text, string | متن و محل شکایت |
| `status` | string | وضعیت بررسی |
| `assigned_cadet_id`, `assigned_officer_id` | FK | مسئولین بررسی |
| `review_count` | integer | تعداد رد‌ها (حداکثر ۳) |

**گردش کار وضعیت:**
```
pending → under_cadet_review → under_officer_review → case_created
```

---

### ۵. Evidence (دلیل - انتزاعی)

**هدف:** ذخیره تمام انواع ادله پرونده

**انواع ادله:**

| نوع | توضیح |
|-----|-------|
| `Testimony` | اظهارات شاهدان |
| `Biological` | خون، مو، اثر انگشت (نیاز به تأیید پزشکی قانونی) |
| `Vehicle` | خودروها با شماره پلاک/شاسی |
| `Identification` | اسناد با جفت‌های کلید-مقدار |
| `OtherEvidence` | اقلام متفرقه |

---

### ۶. DetectiveBoard (برد کارآگاهی)

**هدف:** فضای کار بصری تحقیقات

**اجزا:**

| موجودیت | توضیح |
|---------|-------|
| `BoardItem` | دلیل یا یادداشت با موقعیت‌ها |
| `BoardConnection` | خطوط قرمز اتصال موارد مرتبط |

---

### ۷. Suspect (مظنون)

**هدف:** ردیابی مظنونین در چرخه حیات تحقیقات

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `case_id`, `user_id` | FK | پرونده و کاربر مظنون |
| `status` | string | وضعیت تعقیب |
| `wanted_score` | integer | امتیاز اولویت محاسبه‌شده |
| `crime_level` | integer | سطح جرم (۱-۴) |

**گردش کار وضعیت:**
```
identified → wanted → intense_wanted → arrested
```

---

### ۸. Interrogation (بازجویی)

**هدف:** ثبت بازجویی‌های مظنونین

**فیلدهای کلیدی:**

| فیلد | نوع | توضیح |
|------|-----|-------|
| `case_id`, `suspect_id` | FK | پرونده و مظنون |
| `detective_score`, `sergeant_score` | integer | احتمال گناهکاری (۱-۱۰) |
| `status` | string | وضعیت بازجویی |
| `result` | string | نتیجه (culprit/acquitted) |

---

### ۹. Trial (دادگاه)

**هدف:** رسیدگی‌های دادگاه و احکام

**اجزا:**

| موجودیت | توضیح |
|---------|-------|
| `Trial` | انتساب پرونده به قاضی |
| `Defendant` | مظنون در دادگاه |
| `Verdict` | حکم (guilty/innocent با مجازات) |

---

### ۱۰. Reward (پاداش)

**هدف:** تشویق اطلاعات شهروندان

**فرمول محاسبه:**

```
پاداش = max(Lj) × max(Di) × ۲۰,۰۰۰,۰۰۰ ریال

Lj: حداکثر روزهای تعقیب در جرم
Di: حداکثر سطح جرم (۱-۴)
```

---

## پکیج‌های NPM استفاده‌شده

### ۱. React (نسخه ۱۹.۲.۰)

| عنوان | توضیح |
|-------|-------|
| **هدف** | کتابخانه کامپوننت UI |
| **دلیل انتخاب** | معماری مبتنی بر کامپوننت، Virtual DOM کارآمد، اکوسیستم قوی |

---

### ۲. TypeScript (نسخه ۵.۹.۳)

| عنوان | توضیح |
|-------|-------|
| **هدف** | ابرمتن جاوااسکریپت با تایپ امن |
| **دلیل انتخاب** | شناسایی خطاها در کامپایل، تکمیل خودکار بهتر، نگهداری آسان‌تر |

---

### ۳. TailwindCSS (نسخه ۴.۲.۰)

| عنوان | توضیح |
|-------|-------|
| **هدف** | فریم‌ورک CSS Utility-First |
| **دلیل انتخاب** | توسعه سریع UI، سیستم طراحی یکپارچه، باندل کوچک |

---

### ۴. Zustand (نسخه ۵.۰.۱۱)

| عنوان | توضیح |
|-------|-------|
| **هدف** | مدیریت State |
| **دلیل انتخاب** | کمترین Boilerplate، بدون نیاز به Provider، پشتیبانی از TypeScript |

---

### ۵. React Router (نسخه ۷.۱۳.۰)

| عنوان | توضیح |
|-------|-------|
| **هدف** | مسیریابی سمت کلاینت |
| **دلیل انتخاب** | مسیریابی اعلامی، Routeهای تودرتو، پشتیبانی از Routeهای محافظت‌شده |

---

### ۶. Ant Design (antd) (نسخه ۶.۳.۰)

| عنوان | توضیح |
|-------|-------|
| **هدف** | کتابخانه کامپوننت UI |
| **دلیل انتخاب** | کامپوننت‌های حرفه‌ای آماده، اعتبارسنجی فرم داخلی، کاهش زمان توسعه |

---

## نمونه کدهای تولید شده با هوش مصنوعی

### نمونه ۱: مدیریت احراز هویت با Zustand

کد زیر مدیریت State احراز هویت را با استفاده از Zustand پیاده‌سازی می‌کند:

```typescript
// frontend/src/store/authStore.ts
import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  setAuth: (accessToken: string, refreshToken: string, user: User) => void;
  logout: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,

      setAuth: (accessToken, refreshToken, user) => {
        set({ accessToken, refreshToken, user });
      },

      logout: () => {
        set({ accessToken: null, refreshToken: null, user: null });
      },

      isAuthenticated: () => {
        return !!get().accessToken;
      },
    }),
    {
      name: "auth-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
    },
  ),
);
```

| عنوان | توضیح |
|-------|-------|
| **مشارکت هوش مصنوعی** | تولید ساختار پایه Zustand store با قابلیت persist |
| **تغییرات انسانی** | افزودن تایپ‌های اختصاصی پروژه و یکپارچه‌سازی با API |

---

### نمونه ۲: ماژول تعقیب فشرده داشبورد

این کامپوننت لیست مظنونین تحت تعقیب فشرده را در داشبورد نمایش می‌دهد:

```typescript
// frontend/src/features/dashboard/modules/IntensePursuitModule.tsx
export function IntensePursuitModule() {
  const [state, setState] = useState<IntensePursuitState>({
    data: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    const fetchData = async () => {
      try {
        const suspects = await getIntenseWantedSuspects();
        setState({ data: suspects, loading: false, error: null });
      } catch (error: any) {
        setState({
          data: null,
          loading: false,
          error: error?.message ?? "Failed to load suspects.",
        });
      }
    };
    fetchData();
  }, []);

  return (
    <Card title="تعقیب فشرده" bordered={false}>
      {state.loading ? (
        <Skeleton active paragraph={{ rows: 3 }} />
      ) : state.error ? (
        <Alert type="error" message={state.error} showIcon />
      ) : (
        <List
          dataSource={state.data?.slice(0, 5) ?? []}
          renderItem={(item) => (
            <List.Item>
              <List.Item.Meta
                title={item.full_name}
                description={
                  <>
                    <Tag color="geekblue">{item.crime_level}</Tag>
                    <Tag color="gold">Days: {item.days_under_pursuit}</Tag>
                    <Tag color="red">Reward: {item.reward_amount.toLocaleString()} ریال</Tag>
                  </>
                }
              />
            </List.Item>
          )}
        />
      )}
    </Card>
  );
}
```

| عنوان | توضیح |
|-------|-------|
| **مشارکت هوش مصنوعی** | تولید ساختار کامپوننت با Loading و Error state |
| **تغییرات انسانی** | سفارشی‌سازی نمایش داده‌ها و فرمت‌بندی اعداد |

---

### نمونه ۳: مدل پرونده با مدیریت وضعیت

مدل BaseCase با پیاده‌سازی الگوی State Machine برای گردش کار پرونده:

```python
# backend/police_department/apps/cases/models.py
class BaseCase(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=255)
    occurred_at = models.DateTimeField()

    detective = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    sergeant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    captain = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        UNDER_CAPTAIN_REVIEW = 'under_captain_review', 'Under Captain Review'
        INVESTIGATION_BY_DETECTIVE = 'investigation_by_detective', 'Investigation'
        SUSPECT_ASSIGNED = 'suspect_assigned', 'Suspect Assigned'
        INTERROGATION_STARTED = 'interrogation_started', 'Interrogation'
        PRE_TRIAL_PREPARATION = 'pre_trial_preparation', 'Pre-trial'
        TRIAL_HELD = 'trial_held', 'Trial Held'
        CLOSED = 'closed', 'Closed'

    status = models.CharField(max_length=50, choices=Status.choices, default=Status.CREATED)

    def assign_detective(self, user, assigned_by):
        if not user.main_role.has_perm('cases.can_be_detective'):
            raise ValidationError("User not qualified to be detective")
        if self.status != self.Status.UNDER_CAPTAIN_REVIEW:
            raise ValidationError(f"Cannot assign detective in {self.status} status")
        self.detective = user
        self.status = self.Status.INVESTIGATION_BY_DETECTIVE
        self.save()
        return self
```

| عنوان | توضیح |
|-------|-------|
| **مشارکت هوش مصنوعی** | تولید ساختار اولیه مدل با فیلدهای اصلی و انتخاب‌گر وضعیت |
| **تغییرات انسانی** | افزودن متدهای انتساب نقش‌ها، اعتبارسنجی انتقال وضعیت، تاریخچه تغییرات |

---

### نمونه ۴: Serializer چندریختی برای ادله

Serializer اختصاصی برای مدیریت انواع مختلف ادله با وراثت چندگانه:

```python
# backend/police_department/apps/evidence/serializers.py
class EvidenceDetailSerializer(serializers.ModelSerializer):
    details = serializers.SerializerMethodField()
    attachments = EvidenceAttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = Evidence
        fields = ["id", "case_id", "title", "evidence_type", "details", "attachments"]

    @extend_schema_field(serializers.DictField())
    def get_details(self, obj):
        bio = getattr(obj, "biological", None)
        if bio:
            return {
                "sample_type": bio.sample_type,
                "dna_result": bio.dna_result,
                "database_match": bio.database_match_id,
            }
        testimony = getattr(obj, "testimony", None)
        if testimony:
            return {
                "witness": testimony.witness_id,
                "transcript": testimony.transcript,
            }
        vehicle = getattr(obj, "vehicle", None)
        if vehicle:
            return {
                "number": vehicle.number,
                "model": vehicle.model,
                "color": vehicle.color,
            }
        return {}
```

| عنوان | توضیح |
|-------|-------|
| **مشارکت هوش مصنوعی** | تولید ساختار پایه Serializer با متد get_details |
| **تغییرات انسانی** | افزودن پشتیبانی برای تمام انواع ادله، مدیریت فایل‌های آپلودشده |

---

## نقاط قوت و ضعف هوش مصنوعی

### توسعه فرانت‌اند

#### نقاط قوت

| ردیف | توضیح |
|------|-------|
| ۱ | **ساخت نمونه سریع:** تولید Boilerplate کامپوننت‌ها، صرفه‌جویی در زمان برای الگوهای تکراری UI |
| ۲ | **بهترین روش‌ها:** استفاده صحیح از React Hooks، ساختارهای بهینه کامپوننت |
| ۳ | **کیفیت کد:** کد TypeScript با تایپ امن، قراردادهای نام‌گذاری یکپارچه |
| ۴ | **کمک یادگیری:** توضیح شفاف مفاهیم پیچیده، ارائه رویکردهای جایگزین |

#### نقاط ضعف

| ردیف | توضیح |
|------|-------|
| ۱ | **درک زمینه:** گاهی نیازمندی‌های خاص پروژه را از دست می‌داد |
| ۲ | **پیچیده‌نمایی:** پیشنهاد راه‌حل‌های بیش از حد پیچیده، نیاز به ساده‌سازی |
| ۳ | **ناهماهنگی استایل:** CSS تولید شده با Tailwind همخوانی نداشت |
| ۴ | **مدیریت State:** الگوهای ناسازگار، عدم توجه به ساختار Zustand Store |

---

### توسعه بک‌اند

#### نقاط قوت

| ردیف | توضیح |
|------|-------|
| ۱ | **طراحی مدل:** کمک به طراحی طرح‌واره‌های دیتابیس نرمال‌شده |
| ۲ | **Serializersهای DRF:** کلاس‌های Serializer جامع با منطق اعتبارسنجی |
| ۳ | **مستندات API:** توضیحات OpenAPI/Swagger، نمونه درخواست/پاسخ |
| ۴ | **تولید تست:** قالب‌های تست واحد، سناریوهای مورد تست |

#### نقاط ضعف

| ردیف | توضیح |
|------|-------|
| ۱ | **ظرایف Django ORM:** کوئری‌های ناکارآمد، نیاز به بهینه‌سازی دستی |
| ۲ | **منطق مجوز:** بررسی‌های عمومی، عدم درک کامل پیچیدگی RBAC |
| ۳ | **منطق کسب‌وکار:** موارد خاص در انتقال‌های گردش کار را از دست می‌داد |
| ۴ | **مشکلات یکپارچه‌سازی:** پکیج‌هایی با مشکلات سازگاری، عدم توجه به Docker |

---

## تحلیل نیازمندی‌ها

### نیازمندی‌های اولیه

#### نیازمندی‌های عملکردی

| ردیف | حوزه | توضیح |
|------|------|-------|
| ۱ | مدیریت کاربر | ثبت‌نام و ورود با چندین شناسه، انتساب نقش توسط مدیر |
| ۲ | مدیریت پرونده | ایجاد پرونده مبتنی بر شکایت، گردش کار با انتقال وضعیت |
| ۳ | مدیریت ادله | انواع متعدد ادله، تأیید پزشکی قانونی برای ادله بیولوژیکی |
| ۴ | ابزارهای تحقیقات | برد کارآگاهی با اتصالات بصری، ردیابی و امتیازدهی مظنونین |
| ۵ | فرآیند دادگاه | مستندسازی رسیدگی‌ها، ثبت حکم، بستن پرونده |
| ۶ | ویژگی‌های اضافی | تعقیب فشرده با محاسبه پاداش، یکپارچه‌سازی درگاه پرداخت |


---

### تحلیل تصمیم‌های طراحی

#### تصمیم ۱: مدل‌های پایه انتزاعی برای Case و Evidence

| جنبه | توضیح |
|------|-------|
| **نقاط قوت** | کاهش تکرار کد، نام‌گذاری فیلدها یکپارچه، افزودن انواع جدید ادله آسان‌تر |
| **نقاط ضعف** | کوئری‌های پیچیده‌تر برای انواع خاص ادله، نیاز به برنامه‌ریزی دقیق Migration |
| **نتیجه** | تصمیم خوب - نگهداری را بهبود بخشید |

---

#### تصمیم ۲: Zustand برای مدیریت State

| جنبه | توضیح |
|------|-------|
| **نقاط قوت** | کمترین Boilerplate، درک و اشکال‌زدایی آسان، بدون تودرتویی Provider |
| **نقاط ضعف** | ساختاریافته کمتر نسبت به Redux |
| **نتیجه** | تصمیم خوب - عالی برای مقیاس پروژه |

---

#### تصمیم ۳: TailwindCSS نسخه ۴

| جنبه | توضیح |
|------|-------|
| **نقاط قوت** | جدیدترین ویژگی‌ها و بهینه‌سازی‌ها، پیکربندی CSS-First، اندازه باندل کوچک‌تر |
| **نقاط ضعف** | پشتیبانی کمتر جامعه (نسخه جدید)، تغییرات شکستن نسبت به نسخه ۳ |
| **نتیجه** | ترکیبی - باعث برخی مشکلات یکپارچه‌سازی با Ant Design شد |

---

#### تصمیم ۴: ساختار Monorepo

| جنبه | توضیح |
|------|-------|
| **نقاط قوت** | یک مخزن برای فرانت‌اند و بک‌اند، هماهنگی آسان‌تر بین تیم‌ها |
| **نقاط ضعف** | اندازه مخزن بزرگ‌تر، تداخل Merge احتمالی |
| **نتیجه** | تصمیم خوب - هماهنگی تیم را بهبود بخشید |

---

#### تصمیم ۵: حالت Strict تایپ‌اسکریپت

| جنبه | توضیح |
|------|-------|
| **نقاط قوت** | شناسایی بسیاری از باگ‌ها در زمان کامپایل، پشتیبانی بهتر IDE |
| **نقاط ضعف** | توسعه اولیه کندتر، کد پرحرف‌تر |
| **نتیجه** | تصمیم عالی - از خطاهای Runtime جلوگیری کرد |

---
