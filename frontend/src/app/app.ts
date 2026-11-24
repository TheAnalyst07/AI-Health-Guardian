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

@Component({
  selector: 'app-root',
  imports: [],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {

  private readonly http = inject(HttpClient);

  backendStatus = signal('Checking backend...');

  selectedFile = signal<File | null>(null);

  isUploading = signal(false);
  uploadMessage = signal('');

  policyData = signal<PolicyInformation | null>(null);

  additionalConditions = signal<AdditionalConditions | null>(null);

  question = signal('');
  isAsking = signal(false);
  questionResponse = signal<PolicyQuestionResponse | null>(null);
  questionError = signal('');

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
      file.type !== 'application/pdf'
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

    if (!file || this.isUploading()) {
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
}