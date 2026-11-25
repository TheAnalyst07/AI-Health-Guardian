import { Component, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';

interface PolicyField {
  value: string | null;
  page: number | null;
}

interface PolicyInformation {
  insurance_company: PolicyField;
  policy_number: PolicyField;
  sum_insured: PolicyField;
  policy_start_date: PolicyField;
  policy_end_date: PolicyField;
  waiting_period: PolicyField;
  co_payment: PolicyField;
  room_rent_limit: PolicyField;
  exclusions: PolicyField;
}

interface AdditionalConditions {
  waiting_periods: PolicyField[];
  exclusions: PolicyField[];
}

interface PolicyAnalysisResponse {
  filename: string;
  is_insurance_document: boolean;
  message: string;
  policy_information: PolicyInformation | null;
  additional_conditions: AdditionalConditions | null;
}

interface PolicySource {
  page: number;
  text: string;
  score: number;
}

interface PolicyQuestionResponse {
  question: string;
  answer: string;
  sources: PolicySource[];
}

interface HospitalDetails {
  hospital_name: string | null;
  bill_number: string | null;
  admission_date: string | null;
  discharge_date: string | null;
}

interface HospitalExpense {
  description: string;
  category: string;
  amount: number;
  page: number;
  service_date: string | null;
  quantity: number | null;
  unit_rate: number | null;
  calculated_amount: number | null;
  amount_difference: number | null;
  warnings: string[];
}

interface MissingInformation {
  description: string;
  page: number;
  warnings: string[];
}

interface HospitalBillAnalysis {
  hospital_details?: HospitalDetails;
  expenses: HospitalExpense[];
  calculated_total: number;
  stated_total: number | null;
  stated_total_page: number | null;
  difference: number | null;
  potential_duplicates: HospitalExpense[];
  missing_information?: MissingInformation[];
  message: string;
}

interface HospitalBillResponse {
  filename: string;
  total_pages: number;
  analysis: HospitalBillAnalysis;
}

@Component({
  selector: 'app-root',
  imports: [],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {

  readonly Math = Math;

  private readonly http = inject(HttpClient);

  backendStatus = signal('Checking backend...');

  // Insurance policy
  selectedFile = signal<File | null>(null);
  isUploading = signal(false);
  uploadMessage = signal('');

  policyData = signal<PolicyInformation | null>(null);
  additionalConditions = signal<AdditionalConditions | null>(null);

  // Policy Q&A
  question = signal('');
  isAsking = signal(false);
  questionResponse = signal<PolicyQuestionResponse | null>(null);
  questionError = signal('');

  // Hospital bill
  selectedBillFile = signal<File | null>(null);
  isAnalyzingBill = signal(false);
  billMessage = signal('');
  billData = signal<HospitalBillAnalysis | null>(null);

  policyFields = computed(() => {
    const policy = this.policyData();

    if (!policy) {
      return [];
    }

    return [
      { label: 'Insurance Company', data: policy.insurance_company },
      { label: 'Policy Number', data: policy.policy_number },
      { label: 'Sum Insured', data: policy.sum_insured },
      { label: 'Policy Start Date', data: policy.policy_start_date },
      { label: 'Policy End Date', data: policy.policy_end_date },
      { label: 'Co-payment', data: policy.co_payment },
      { label: 'Room Accommodation', data: policy.room_rent_limit }
    ];
  });

  constructor() {
    this.checkBackendHealth();
  }

  checkBackendHealth(): void {
    this.http
      .get<{ status: string }>('http://localhost:8000/health')
      .subscribe({
        next: response => {
          this.backendStatus.set(response.status);
        },
        error: () => {
          this.backendStatus.set('Backend connection failed');
        }
      });
  }

  // =====================================================
  // INSURANCE POLICY ANALYZER
  // =====================================================

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.selectedFile.set(null);
    this.policyData.set(null);
    this.additionalConditions.set(null);
    this.uploadMessage.set('');

    this.question.set('');
    this.questionResponse.set(null);
    this.questionError.set('');

    if (!file) {
      return;
    }

    if (
      !file.name.toLowerCase().endsWith('.pdf') ||
      (file.type && file.type !== 'application/pdf')
    ) {
      this.uploadMessage.set('Please select a valid PDF file.');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      this.uploadMessage.set('PDF must not exceed 10 MB.');
      return;
    }

    this.selectedFile.set(file);
  }

  analyzePolicy(): void {
    const file = this.selectedFile();

    if (!file || this.isUploading() || this.isAsking()) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    this.isUploading.set(true);
    this.policyData.set(null);
    this.additionalConditions.set(null);
    this.questionResponse.set(null);
    this.questionError.set('');
    this.uploadMessage.set('Analyzing insurance policy...');

    this.http
      .post<PolicyAnalysisResponse>(
        'http://localhost:8000/analyze-policy',
        formData
      )
      .subscribe({
        next: response => {
          if (
            response.is_insurance_document &&
            response.policy_information
          ) {
            this.policyData.set(response.policy_information);

            this.additionalConditions.set(
              response.additional_conditions ?? null
            );

            this.uploadMessage.set(
              'Policy information extracted. Please verify all conditions against the original document.'
            );
          } else {
            this.uploadMessage.set(response.message);
          }

          this.isUploading.set(false);
        },
        error: error => {
          this.uploadMessage.set(
            typeof error.error?.detail === 'string'
              ? error.error.detail
              : 'Unable to analyze the PDF.'
          );

          this.isUploading.set(false);
        }
      });
  }

  getWaitingPeriods(): PolicyField[] {
    const conditions = this.additionalConditions();

    if (conditions?.waiting_periods?.length) {
      return conditions.waiting_periods;
    }

    const fallback = this.policyData()?.waiting_period;

    return fallback?.value ? [fallback] : [];
  }

  getExclusions(): PolicyField[] {
    const conditions = this.additionalConditions();

    if (conditions?.exclusions?.length) {
      return conditions.exclusions;
    }

    const fallback = this.policyData()?.exclusions;

    return fallback?.value ? [fallback] : [];
  }

  // =====================================================
  // POLICY Q&A
  // =====================================================

  onQuestionChanged(event: Event): void {
    const input = event.target as HTMLTextAreaElement;
    this.question.set(input.value);
  }

  askPolicy(): void {
    const file = this.selectedFile();
    const currentQuestion = this.question().trim();

    if (
      !file ||
      !this.policyData() ||
      !currentQuestion ||
      currentQuestion.length > 500 ||
      this.isAsking() ||
      this.isUploading()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append('file', file);
    formData.append('question', currentQuestion);

    this.isAsking.set(true);
    this.questionResponse.set(null);
    this.questionError.set('');

    this.http
      .post<PolicyQuestionResponse>(
        'http://localhost:8000/ask-policy',
        formData
      )
      .subscribe({
        next: response => {
          this.questionResponse.set(response);
          this.isAsking.set(false);
        },
        error: error => {
          this.questionError.set(
            typeof error.error?.detail === 'string'
              ? error.error.detail
              : 'Unable to retrieve policy information.'
          );

          this.isAsking.set(false);
        }
      });
  }

  // =====================================================
  // HOSPITAL BILL ANALYZER
  // =====================================================

  onBillFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.selectedBillFile.set(null);
    this.billData.set(null);
    this.billMessage.set('');

    if (!file) {
      return;
    }

    if (
      !file.name.toLowerCase().endsWith('.pdf') ||
      (file.type && file.type !== 'application/pdf')
    ) {
      this.billMessage.set(
        'Please select a valid hospital bill PDF.'
      );
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      this.billMessage.set('PDF must not exceed 10 MB.');
      return;
    }

    this.selectedBillFile.set(file);
  }

  analyzeHospitalBill(): void {
    const file = this.selectedBillFile();

    if (!file || this.isAnalyzingBill()) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    this.isAnalyzingBill.set(true);
    this.billData.set(null);
    this.billMessage.set('Analyzing hospital bill...');

    this.http
      .post<HospitalBillResponse>(
        'http://localhost:8000/hospital-bill/analyze',
        formData
      )
      .subscribe({
        next: response => {
          this.billData.set(response.analysis);

          this.billMessage.set(
            'Hospital bill processed. Review the detailed analysis below.'
          );

          this.isAnalyzingBill.set(false);
        },
        error: error => {
          this.billMessage.set(
            typeof error.error?.detail === 'string'
              ? error.error.detail
              : 'Unable to analyze the hospital bill.'
          );

          this.isAnalyzingBill.set(false);
        }
      });
  }

  // =====================================================
  // DUPLICATE DETECTION HELPERS
  // =====================================================

  private getExpenseKey(expense: HospitalExpense): string {
    return JSON.stringify([
      expense.description.trim().toLowerCase(),
      expense.service_date ?? null,
      expense.quantity ?? null,
      expense.unit_rate ?? null,
      expense.amount
    ]);
  }

  isPotentialDuplicate(expense: HospitalExpense): boolean {
    const bill = this.billData();

    if (!bill) {
      return false;
    }

    const expenseKey = this.getExpenseKey(expense);

    // The backend returns one entry for each additional
    // matching charge. Compare values rather than references.
    const duplicateKeyExists = bill.potential_duplicates.some(
      duplicate => this.getExpenseKey(duplicate) === expenseKey
    );

    if (!duplicateKeyExists) {
      return false;
    }

    // Require at least two matching expense rows.
    // This highlights every row in the matching group.
    const matchingCount = bill.expenses.filter(
      item => this.getExpenseKey(item) === expenseKey
    ).length;

    return matchingCount > 1;
  }

  hasArithmeticMismatch(expense: HospitalExpense): boolean {
    return (
      expense.amount_difference !== null &&
      Math.abs(expense.amount_difference) > 0.01
    );
  }

  needsReview(expense: HospitalExpense): boolean {
    return (
      this.isPotentialDuplicate(expense) ||
      this.hasArithmeticMismatch(expense) ||
      expense.warnings.length > 0
    );
  }

  getExpenseStatus(expense: HospitalExpense): string {
    if (this.hasArithmeticMismatch(expense)) {
      return 'Amount mismatch';
    }

    if (this.isPotentialDuplicate(expense)) {
      return 'Possible duplicate';
    }

    if (expense.warnings.length > 0) {
      return 'Missing details';
    }

    return 'No issue detected';
  }

  getArithmeticMismatchCount(): number {
    const bill = this.billData();

    if (!bill) {
      return 0;
    }

    return bill.expenses.filter(
      expense => this.hasArithmeticMismatch(expense)
    ).length;
  }

  getMissingInformationCount(): number {
    return this.billData()?.missing_information?.length ?? 0;
  }

  getHospitalDetails(): HospitalDetails {
    return this.billData()?.hospital_details ?? {
      hospital_name: null,
      bill_number: null,
      admission_date: null,
      discharge_date: null
    };
  }

  displayValue(
    value: string | number | null | undefined
  ): string {
    if (
      value === null ||
      value === undefined ||
      value === ''
    ) {
      return 'Not provided';
    }

    return String(value);
  }

  formatCurrency(amount: number | null): string {
    if (amount === null) {
      return 'Not available';
    }

    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(amount);
  }
}