import {
  Component,
  inject,
  signal,
  computed
} from '@angular/core';

import {
  HttpClient,
  HttpErrorResponse
} from '@angular/common/http';

import {
  RouterLink
} from '@angular/router';


// =====================================================
// INTERFACES
// =====================================================

interface ExtractedField {
  value: string | null;
  page: number | null;
}

interface PolicyInformation {
  [key: string]: ExtractedField;
}

interface PolicyCondition {
  value: string;
  page: number | null;
}

interface AdditionalConditions {
  waiting_periods: PolicyCondition[];
  exclusions: PolicyCondition[];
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

interface DisplayField {
  key: string;
  label: string;
  data: ExtractedField;
}


// =====================================================
// COMPONENT
// =====================================================

@Component({
  selector: 'app-policy-analyzer',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './policy-analyzer.html',
  styleUrl: './policy-analyzer.scss'
})
export class PolicyAnalyzer {

  private readonly http = inject(HttpClient);

  private readonly apiUrl = 'http://localhost:8000';

  private readonly maxFileSize = 10 * 1024 * 1024;

  // =====================================================
  // STATE
  // =====================================================

  selectedFile = signal<File | null>(null);

  isUploading = signal(false);
  isAsking = signal(false);

  uploadMessage = signal('');
  errorMessage = signal('');

  policyData = signal<PolicyAnalysisResponse | null>(null);

  question = signal('');

  questionResponse = signal<PolicyQuestionResponse | null>(null);

  questionError = signal('');

  // =====================================================
  // POLICY FIELDS
  // =====================================================

  private readonly fieldDefinitions = [
    { key: 'insurance_company', label: 'Insurance Company' },
    { key: 'policy_number', label: 'Policy Number' },
    { key: 'sum_insured', label: 'Sum Insured' },
    { key: 'policy_start_date', label: 'Policy Start Date' },
    { key: 'policy_end_date', label: 'Policy End Date' },
    { key: 'waiting_period', label: 'Waiting Period' },
    { key: 'co_payment', label: 'Co-payment' },
    { key: 'room_rent_limit', label: 'Room Rent Limit' },
    { key: 'exclusions', label: 'Exclusions' }
  ];

  // =====================================================
  // COMPUTED POLICY FIELDS
  // =====================================================

  policyFields = computed<DisplayField[]>(() => {

    const information =
      this.policyData()?.policy_information;

    if (!information) {
      return [];
    }

    return this.fieldDefinitions.map(field => ({

      key: field.key,

      label: field.label,

      data: information[field.key] ?? {
        value: null,
        page: null
      }

    }));
  });

  // =====================================================
  // COMPUTED WAITING PERIODS
  // =====================================================

  waitingPeriods = computed<PolicyCondition[]>(() => {

    return (
      this.policyData()
        ?.additional_conditions
        ?.waiting_periods ?? []
    );

  });

  // =====================================================
  // COMPUTED EXCLUSIONS
  // =====================================================

  exclusions = computed<PolicyCondition[]>(() => {

    return (
      this.policyData()
        ?.additional_conditions
        ?.exclusions ?? []
    );

  });

  // =====================================================
  // PDF SELECTION
  // =====================================================

  onFileSelected(event: Event): void {

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.selectedFile.set(null);

    this.policyData.set(null);
    this.questionResponse.set(null);

    this.uploadMessage.set('');
    this.errorMessage.set('');
    this.questionError.set('');

    this.question.set('');

    if (!file) {
      return;
    }

    if (!file.name.toLowerCase().endsWith('.pdf')) {

      this.errorMessage.set(
        'Please select a PDF document.'
      );

      input.value = '';
      return;
    }

    if (file.size === 0) {

      this.errorMessage.set(
        'The selected PDF is empty.'
      );

      input.value = '';
      return;
    }

    if (file.size > this.maxFileSize) {

      this.errorMessage.set(
        'PDF file size must not exceed 10 MB.'
      );

      input.value = '';
      return;
    }

    this.selectedFile.set(file);
  }

  // =====================================================
  // ANALYZE POLICY
  // =====================================================

  analyzePolicy(): void {

    const file = this.selectedFile();

    if (
      !file ||
      this.isUploading() ||
      this.isAsking()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append(
      'file',
      file,
      file.name
    );

    this.isUploading.set(true);

    this.uploadMessage.set('');
    this.errorMessage.set('');

    this.policyData.set(null);
    this.questionResponse.set(null);
    this.questionError.set('');

    this.http.post<PolicyAnalysisResponse>(
      `${this.apiUrl}/analyze-policy`,
      formData
    ).subscribe({

      next: response => {

        this.isUploading.set(false);

        this.uploadMessage.set(
          response.message
        );

        if (!response.is_insurance_document) {

          this.errorMessage.set(
            'The uploaded document could not be confidently identified as a health insurance policy.'
          );

          return;
        }

        this.policyData.set(response);
      },

      error: (error: HttpErrorResponse) => {

        this.isUploading.set(false);

        this.errorMessage.set(
          this.getErrorMessage(
            error,
            'Unable to analyze the policy. Please check the PDF and backend connection.'
          )
        );
      }

    });
  }

  // =====================================================
  // QUESTION INPUT
  // =====================================================

  onQuestionChanged(event: Event): void {

    const input = event.target as HTMLTextAreaElement;

    this.question.set(input.value);

    this.questionResponse.set(null);
    this.questionError.set('');
  }

  // =====================================================
  // ASK POLICY QUESTION
  // =====================================================

  askPolicy(): void {

    const file = this.selectedFile();

    const text = this.question().trim();

    if (
      !file ||
      !this.policyData() ||
      !text ||
      this.isAsking() ||
      this.isUploading()
    ) {
      return;
    }

    if (text.length > 500) {

      this.questionError.set(
        'Question must not exceed 500 characters.'
      );

      return;
    }

    const formData = new FormData();

    formData.append(
      'file',
      file,
      file.name
    );

    formData.append(
      'question',
      text
    );

    this.isAsking.set(true);

    this.questionError.set('');
    this.questionResponse.set(null);

    this.http.post<PolicyQuestionResponse>(
      `${this.apiUrl}/ask-policy`,
      formData
    ).subscribe({

      next: response => {

        this.isAsking.set(false);

        this.questionResponse.set(response);
      },

      error: (error: HttpErrorResponse) => {

        this.isAsking.set(false);

        this.questionError.set(
          this.getErrorMessage(
            error,
            'Unable to retrieve policy information.'
          )
        );
      }

    });
  }

  // =====================================================
  // ERROR HANDLING
  // =====================================================

  private getErrorMessage(
    error: HttpErrorResponse,
    fallback: string
  ): string {

    const detail = error.error?.detail;

    if (typeof detail === 'string') {
      return detail;
    }

    if (error.status === 0) {
      return 'Cannot connect to the backend. Check that FastAPI is running.';
    }

    if (error.status === 413) {
      return 'The uploaded PDF exceeds the allowed file size.';
    }

    return fallback;
  }

  // =====================================================
  // DISPLAY HELPERS
  // =====================================================

  displayValue(value: string | null): string {

    if (!value || !value.trim()) {
      return 'Not found';
    }

    return value;
  }

  getSourceLabel(page: number | null): string {

    if (page === null) {
      return 'Source unavailable';
    }

    return `Page ${page}`;
  }

  // =====================================================
  // RESET
  // =====================================================

  resetAnalysis(): void {

    if (this.isUploading() || this.isAsking()) {
      return;
    }

    this.selectedFile.set(null);

    this.policyData.set(null);

    this.question.set('');

    this.questionResponse.set(null);

    this.uploadMessage.set('');
    this.errorMessage.set('');
    this.questionError.set('');
  }

}